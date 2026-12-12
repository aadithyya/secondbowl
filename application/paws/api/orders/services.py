from django.conf import settings
from django.db import transaction
from core.choices import Verification
from core.models import audit
from core.platform import get_config
from food.models import FoodListing, Suitability, criteria_status, orderability, serves
from shelters.models import Shelter
from .models import Order, OrderItem, Payment
class OrderError(Exception):
    def __init__(self, code, message): super().__init__(message); self.code, self.message = code, message

@transaction.atomic
def create_order(user, shelter_slug, items, method, key):
    """Returns (order, created). Same (user, key) returns the original order without re-reserving stock."""
    if not key: raise OrderError("idempotency_key_required", "Idempotency-Key header is required")
    existing = Order.objects.filter(user=user, idempotency_key=key).first()
    if existing: return existing, False
    from shelters.views import visible_shelters
    shelter = visible_shelters().filter(slug=shelter_slug).first()
    if not shelter: raise OrderError("shelter_unavailable", "This shelter is not available for orders")
    ids = [i.get("listing_id") for i in items]
    if not ids or len(set(ids)) != len(ids): raise OrderError("bad_items", "Choose at least one food, each only once")
    listings = {l.id: l for l in FoodListing.objects.select_for_update().select_related("provider").filter(id__in=sorted(ids))}
    if len(listings) != len(ids): raise OrderError("bad_items", "Unknown food item")
    providers = {l.provider_id for l in listings.values()}
    if len(providers) != 1: raise OrderError("one_provider", "One order can include food from one provider only")
    provider = next(iter(listings.values())).provider
    if provider.verification_status != Verification.VERIFIED: raise OrderError("provider_unavailable", "Provider not available")
    if not serves(provider, shelter): raise OrderError("out_of_area", "This kitchen does not deliver to this shelter's area")
    if method not in provider.fulfillment_methods: raise OrderError("bad_method", "Fulfillment method not offered")
    status = criteria_status(); subtotal, lines = 0, []
    for i in items:
        qty, l = i.get("quantity"), listings[i["listing_id"]]
        if not isinstance(qty, int) or qty < 1: raise OrderError("bad_quantity", "Quantity must be 1 or more")
        ok, why = orderability(l, status)
        if not ok: raise OrderError("not_approved", f"{l.name} can't be ordered: {why}")
        if l.paused: raise OrderError("unavailable", f"{l.name} is paused by the kitchen")
        if qty > l.available_qty: raise OrderError("insufficient_stock", f"Only {l.available_qty} of {l.name} left")
        subtotal += qty * l.price_paise; lines.append((l, qty))
    cfg = get_config(); fee = cfg["fulfillment_fees_paise"].get(method, 0); tax = subtotal * cfg["tax_rate_percent"] // 100
    order = Order.objects.create(user=user, shelter=shelter, provider=provider, fulfillment_method=method,
        subtotal_paise=subtotal, delivery_fee_paise=fee, tax_paise=tax, total_paise=subtotal + fee + tax, idempotency_key=key)
    for l, qty in lines:
        OrderItem.objects.create(order=order, listing=l, quantity=qty, unit_price_paise=l.price_paise)
        l.available_qty -= qty; l.save(update_fields=["available_qty"])
    order.apply("PENDING_PAYMENT", f"user:{user.id}")
    return order, True

@transaction.atomic
def record_payment_success(order_id, gateway, gateway_ref):
    """Idempotent: a repeated callback for the same gateway_ref changes nothing. Returns True if newly recorded."""
    order = Order.objects.select_for_update().get(pk=order_id)
    payment, created = Payment.objects.get_or_create(gateway_ref=gateway_ref,
        defaults=dict(order=order, gateway=gateway, amount_paise=order.total_paise))
    if payment.order_id != order.id: raise OrderError("ref_conflict", "Payment reference belongs to another order")
    if created and order.status == "PENDING_PAYMENT": order.apply("PAID", f"gateway:{gateway}", gateway_ref)
    return created

STEPS = [("PAID", "Paid"), ("PROVIDER_CONFIRMED", "Provider accepted"), ("PREPARING", "Preparing"),
         ("FULFILLMENT_IN_PROGRESS", "On the way"), ("DELIVERED", "Delivered"),
         ("SHELTER_RECEIVED", "Shelter received"), ("FEEDING_REPORTED", "Feeding report")]
def timeline(status):
    order = [s for s, _ in STEPS]; cur = order.index(status) if status in order else (len(order) if status == "COMPLETED" else -1)
    return [{"label": lbl, "state": "done" if i < cur or status == "COMPLETED" else "current" if i == cur else "todo"}
            for i, (_, lbl) in enumerate(STEPS)]

PROVIDER_TARGETS = {"PROVIDER_CONFIRMED", "PROVIDER_REJECTED", "PREPARING", "FULFILLMENT_IN_PROGRESS", "DELIVERED"}
@transaction.atomic
def provider_advance(user, ref, target):
    """Provider staff move their own orders forward. The state machine rejects any illegal jump."""
    if target not in PROVIDER_TARGETS: raise OrderError("bad_target", "Providers cannot set that status")
    order = Order.objects.select_for_update().filter(reference=ref, provider__members__user=user).first()
    if not order: raise OrderError("not_found", "Order not found")
    from .state_machine import InvalidTransition
    try: order.apply(target, f"provider:{user.id}")
    except InvalidTransition: raise OrderError("bad_transition", f"Cannot go from {order.status} to {target}")
    if target == "PROVIDER_REJECTED": release_stock(order)
    return order

def release_stock(order):
    for it in order.items.select_related("listing").select_for_update():
        it.listing.available_qty += it.quantity; it.listing.save(update_fields=["available_qty"])

@transaction.atomic
def fail_payment(order_id, gateway):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status == "PENDING_PAYMENT": order.apply("PAYMENT_FAILED", f"gateway:{gateway}"); return True
    return False                                           # repeated or late callback: nothing to do

def expire_unpaid_orders(minutes=None, now=None):
    """Cancel orders never paid within the window and give their stock back. Safe to run repeatedly (cron)."""
    from datetime import timedelta
    from django.utils import timezone
    cutoff = (now or timezone.now()) - timedelta(minutes=minutes or get_config()["unpaid_order_minutes"]); n = 0
    for pk in Order.objects.filter(status__in=["PENDING_PAYMENT", "PAYMENT_FAILED"], created_at__lt=cutoff).values_list("pk", flat=True):
        with transaction.atomic():
            o = Order.objects.select_for_update().get(pk=pk)
            if o.status in ("PENDING_PAYMENT", "PAYMENT_FAILED"):
                o.apply("CANCELLED", "system", "unpaid_expired"); release_stock(o); n += 1
    return n

def _locked(ref, **flt):
    o = Order.objects.select_for_update().filter(reference=ref, **flt).first()
    if not o: raise OrderError("not_found", "Order not found")
    return o
@transaction.atomic
def cancel_unpaid(user, ref):
    o = _locked(ref, user=user)
    if o.status not in ("PENDING_PAYMENT", "PAYMENT_FAILED"): raise OrderError("not_cancellable", "Only orders that are not paid yet can be cancelled")
    o.apply("CANCELLED", f"user:{user.id}", "cancelled_by_supporter"); release_stock(o); return o
@transaction.atomic
def retry_payment(user, ref):
    o = _locked(ref, user=user)
    if o.status != "PAYMENT_FAILED": raise OrderError("not_retryable", "Only a failed payment can be retried")
    o.apply("PENDING_PAYMENT", f"user:{user.id}", "payment_retry"); return o
DISPUTABLE = {"PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS", "DELIVERED", "SHELTER_RECEIVED", "FEEDING_REPORTED"}
@transaction.atomic
def start_refund(admin, ref, note):
    note = (note or "").strip()
    if not note: raise OrderError("notes_required", "Say why this order is being refunded")
    o = _locked(ref)
    if o.status not in ("PAID", "PROVIDER_REJECTED", "PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS"): raise OrderError("not_refundable", "Refunds can start before delivery, or through a dispute")
    was_rejected = o.status == "PROVIDER_REJECTED"; o.apply("REFUND_PENDING", f"admin:{admin.id}", note[:180])
    if not was_rejected: release_stock(o)              # a rejection already returned the stock
    audit(f"admin:{admin.id}", "order.start_refund", f"order:{o.reference}"); return o
@transaction.atomic
def mark_refunded(admin, ref, note):
    note = (note or "").strip()
    if not note: raise OrderError("notes_required", "Record how the refund was paid (for example a transfer reference)")
    o = _locked(ref)
    if o.status != "REFUND_PENDING": raise OrderError("not_refund_pending", "Only a pending refund can be marked as refunded")
    o.apply("REFUNDED", f"admin:{admin.id}", note[:180]); audit(f"admin:{admin.id}", "order.refunded", f"order:{o.reference}")
    from .disputes import record_refund_paid
    record_refund_paid(admin, o, note); return o
