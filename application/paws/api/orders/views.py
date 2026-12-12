import json, uuid
from django.conf import settings
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Order
from .services import OrderError, cancel_unpaid, create_order, fail_payment, record_payment_success, retry_payment, timeline
from .payments import verify_signature
from core.models import audit
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle

def _dispute(o):
    from .disputes import CATEGORIES
    d = o.disputes.order_by("-id").first()
    return d and {"id": d.id, "status": d.status, "category_label": CATEGORIES.get(d.category, d.category), "reason": d.reason, "resolution": d.resolution, "notes": d.notes if d.status == "RESOLVED" else ""}
def _photos(fr):
    from assets import service as media
    from receipts.evidence import signed_url
    new = [{"url": u["url"], "thumb": u["thumb"]} for u in (media.private_urls(a) for a in fr.assets.all()) if u]
    return new + [{"url": signed_url(f.id), "thumb": signed_url(f.id)} for f in fr.files.all()]          # older reports, from before the media system
def _item_photo(listing):
    from assets import service as media
    from assets.models import MediaAsset
    v = media.live_view(MediaAsset.Kind.FOOD_PHOTO, listing); return v and v["urls"]["thumb"]
def order_json(o, provider_view=False):
    from receipts.evidence import signed_url
    rc, fr = getattr(o, "shelter_receipt", None), getattr(o, "feeding_report", None)
    delivered = o.events.filter(to_status="DELIVERED").first()
    extra = {"dispute": _dispute(o), "provider_delivery": {"marked": bool(delivered), "at": delivered and delivered.created_at},
        "shelter_receipt": rc and {"received_at": rc.received_at, "condition": rc.condition, "has_discrepancy": rc.has_discrepancy,
            "lines": [{"item": l.item.listing.name, "ordered": l.item.quantity, "received": l.received_qty} for l in rc.lines.all()]},
        "feeding_report": fr and {"submitted_at": fr.created_at, "notes": fr.notes,
            "photos": _photos(fr),
            "what_this_shows": "A report and photos submitted by the shelter. It is not independent proof that every animal ate the food."}}
    if provider_view and o.fulfillment_method == "DIRECT_DELIVERY" and o.status in ("PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS"):
        extra["delivery_to"] = {"address": o.shelter.private_address, "phone": o.shelter.private_phone, "instructions": o.shelter.delivery_instructions}
    return {**extra, "reference": o.reference, "status": o.status, "shelter": {"name": o.shelter.name, "slug": o.shelter.slug},
        "provider": o.provider.name, "fulfillment_method": o.fulfillment_method,
        "items": [{"id": i.id, "name": i.listing.name, "photo_url": _item_photo(i.listing), "quantity": i.quantity, "unit_price_paise": i.unit_price_paise} for i in o.items.all()],
        "subtotal_paise": o.subtotal_paise, "delivery_fee_paise": o.delivery_fee_paise, "tax_paise": o.tax_paise,
        "total_paise": o.total_paise, "timeline": timeline(o.status),
        "events": [{"to": e.to_status, "at": e.created_at} for e in o.events.all()]}
def mine(request, ref): return get_object_or_404(Order.objects.select_related("shelter", "provider"), reference=ref, user=request.user)
class OrderCreate(APIView):
    throttle_classes, throttle_scope = [ScopedRateThrottle], "orders"
    def get(self, request):
        qs = Order.objects.filter(user=request.user).select_related("shelter").order_by("-id")[:100]
        return Response([{"reference": o.reference, "status": o.status, "shelter": o.shelter.name, "shelter_slug": o.shelter.slug, "total_paise": o.total_paise, "created_at": o.created_at} for o in qs])
    def post(self, request):
        d, key = request.data, request.headers.get("Idempotency-Key", "")
        try:
            try: order, created = create_order(request.user, d.get("shelter"), d.get("items") or [], d.get("fulfillment_method"), key)
            except IntegrityError: order, created = Order.objects.get(user=request.user, idempotency_key=key), False
        except OrderError as e: return Response({"code": e.code, "message": e.message}, status=400)
        return Response(order_json(order), status=201 if created else 200)
class OrderDetail(APIView):
    def get(self, request, ref): return Response(order_json(mine(request, ref)))
class TestPay(APIView):
    """Fake gateway for development only. Not a real payment; disabled unless PAYMENT_GATEWAY=test."""
    def post(self, request, ref):
        if settings.PAYMENT_GATEWAY != "test": raise Http404()
        o = mine(request, ref)
        try: record_payment_success(o.id, "test", request.headers.get("X-Test-Payment-Ref") or f"test_{uuid.uuid4().hex}")
        except OrderError as e: return Response({"code": e.code, "message": e.message}, status=400)
        return Response(order_json(mine(request, ref)))

class PaymentWebhook(APIView):
    """Signed server-to-server callback. Disabled until PAYMENT_WEBHOOK_SECRET is set. Amount must match the order exactly."""
    authentication_classes, permission_classes = [], [AllowAny]
    def post(self, request):
        secret = settings.PAYMENT_WEBHOOK_SECRET
        if not secret: raise Http404()
        raw = request.body
        if not verify_signature(raw, request.headers.get("X-Signature", ""), secret):
            audit("system", "webhook.bad_signature", "payments"); return Response({"code": "bad_signature"}, status=403)
        try: ev = json.loads(raw)
        except ValueError: return Response({"code": "bad_json"}, status=400)
        o = Order.objects.filter(reference=ev.get("order_reference")).first()
        if not o or not ev.get("gateway_ref"): return Response({"code": "unknown_order"}, status=400)
        if ev.get("event") == "payment.succeeded":
            if ev.get("amount_paise") != o.total_paise:
                audit("system", "payment.amount_mismatch", f"order:{o.reference}", got=ev.get("amount_paise"), expected=o.total_paise)
                return Response({"code": "amount_mismatch"}, status=400)
            record_payment_success(o.id, "webhook", ev["gateway_ref"])
        elif ev.get("event") == "payment.failed": fail_payment(o.id, "webhook")
        else: return Response({"code": "unknown_event"}, status=400)
        return Response({"ok": True})

class PublicConfig(APIView):
    """Fees the checkout shows before the order is placed. payment_mode is "test" while the fake gateway is on."""
    permission_classes, authentication_classes = [AllowAny], []
    def get(self, request):
        from core.platform import get_config
        c = get_config()
        return Response({"fulfillment_fees_paise": c["fulfillment_fees_paise"], "tax_rate_percent": c["tax_rate_percent"],
                         "payment_mode": "test" if settings.PAYMENT_GATEWAY == "test" else "live", "food_ordering_open": __import__("food.models", fromlist=["x"]).criteria_status()["signed_off"],  "email_enabled": __import__("notifications.email", fromlist=["x"]).email_enabled()})

def _act(fn, request, ref, *args):
    try: fn(request.user, ref, *args)
    except OrderError as e: return Response({"code": e.code, "message": e.message}, status=404 if e.code == "not_found" else 400)
    return Response(order_json(mine(request, ref)))
class OrderCancel(APIView):
    def post(self, request, ref): return _act(cancel_unpaid, request, ref)
class OrderRetryPayment(APIView):
    def post(self, request, ref): return _act(retry_payment, request, ref)
