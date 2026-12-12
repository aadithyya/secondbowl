import logging
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from core.errors import report
from .email import email_enabled, send_email
log = logging.getLogger(__name__)
CATEGORIES = {"orders": "Orders", "payments": "Payments", "receipt": "Shelter receipt", "feeding": "Feeding reports", "disputes": "Disputes", "shelter_verification": "Shelter verification",
              "provider_verification": "Kitchen verification", "food_approval": "Food approval", "media": "Photos", "profile_changes": "Profile changes"}
MAX_ATTEMPTS = 5
def preference(user, category):
    from .models import NotificationPreference
    p = NotificationPreference.objects.filter(user=user, category=category).first(); return (p.in_app, p.email) if p else (True, True)
def notify(user, category, title, body="", link="", dedupe_key=""):
    """In-app notification and/or a queued email, depending on the person's preferences. Each event notifies a person once (dedupe_key). Never raises: orders must work even if this fails."""
    try:
        from .models import Notification, NotificationDelivery
        in_app, want_email = preference(user, category); made_note = None
        with transaction.atomic():
            if in_app:
                if dedupe_key:
                    made_note, made = Notification.objects.get_or_create(user=user, dedupe_key=dedupe_key, defaults=dict(kind=category, category=category, title=title, body=body, link=link))
                    if not made: return None
                else: made_note = Notification.objects.create(user=user, kind=category, category=category, title=title, body=body, link=link)
            if want_email and user.email and email_enabled():
                fields = dict(category=category, subject=title[:120], body=body[:600], link=link)
                if dedupe_key: NotificationDelivery.objects.get_or_create(user=user, dedupe_key=dedupe_key, defaults=fields)
                else: NotificationDelivery.objects.create(user=user, **fields)
        return made_note
    except Exception as e: report(e, where="notify"); return None
def staff_users():
    U = get_user_model(); return U.objects.filter(Q(is_superuser=True) | Q(groups__name__in=["admin", "operations"]), is_active=True).distinct()
def notify_staff(category, title, body="", link="", dedupe_key=""):
    for u in staff_users(): notify(u, category, title, body, link, f"{dedupe_key}:s{u.id}" if dedupe_key else "")
def notify_shelter(shelter_id, category, title, body="", link="", dedupe_key="", skip=None):
    from shelters.models import ShelterMember
    for m in ShelterMember.objects.filter(shelter_id=shelter_id).select_related("user"):
        if m.user_id != skip: notify(m.user, category, title, body, link, f"{dedupe_key}:sh{m.user_id}" if dedupe_key else "")
def notify_provider(provider_id, category, title, body="", link="", dedupe_key="", skip=None):
    from providers.models import ProviderMember
    for m in ProviderMember.objects.filter(provider_id=provider_id).select_related("user"):
        if m.user_id != skip: notify(m.user, category, title, body, link, f"{dedupe_key}:pr{m.user_id}" if dedupe_key else "")
def deliver_pending(limit=50, now=None):
    """Sends queued emails. Failures are retried after 2, 4, 8 and 16 minutes, then marked FAILED so staff can see them."""
    from .models import NotificationDelivery
    now = now or timezone.now(); sent = failed = 0
    if not email_enabled(): return {"sent": 0, "failed": 0}
    for d in NotificationDelivery.objects.filter(status="PENDING", next_attempt_at__lte=now).select_related("user").order_by("id")[:limit]:
        try:
            if not d.user.email: raise RuntimeError("the person has no email address")
            from django.conf import settings
            send_email(d.user.email, f"SecondBowl: {d.subject}", d.body + (f"\n\n{settings.SITE_URL}{d.link}" if d.link else "")); d.status, d.sent_at = "SENT", now; sent += 1
        except Exception as e:
            d.attempts += 1; d.last_error = str(e)[:300]; report(e, where="email_delivery", delivery=d.id)
            if d.attempts >= MAX_ATTEMPTS: d.status = "FAILED"; failed += 1
            else: d.next_attempt_at = now + timedelta(minutes=2 ** d.attempts)
        d.save()
    return {"sent": sent, "failed": failed}
SUPPORTER = {"PAID": ("Payment confirmed", "is paid. The kitchen will confirm next."), "PAYMENT_FAILED": ("Payment didn't go through", "was not paid. You can try again."),
    "PROVIDER_CONFIRMED": ("The kitchen accepted your order", "was accepted."), "FULFILLMENT_IN_PROGRESS": ("Your order is on the way", "is on its way."),
    "DELIVERED": ("Delivered by the kitchen", "was marked delivered. We are waiting for the shelter to confirm."), "SHELTER_RECEIVED": ("The shelter confirmed receipt", "was received by the shelter."),
    "FEEDING_REPORTED": ("The shelter shared an update", "has a feeding update from the shelter."), "PROVIDER_REJECTED": ("The kitchen could not accept your order", "could not be accepted. A refund will follow."),
    "CANCELLED": ("Order cancelled", "was cancelled."), "REFUND_PENDING": ("Refund started", "will be refunded."), "REFUNDED": ("Refund processed", "has been refunded."),
    "DISPUTED": ("We are looking into your order", "is under review.")}
CATEGORY = {"PAID": "payments", "PAYMENT_FAILED": "payments", "REFUND_PENDING": "payments", "REFUNDED": "payments", "SHELTER_RECEIVED": "receipt", "FEEDING_REPORTED": "feeding", "DISPUTED": "disputes"}
def on_order_event(order, new, note=""):
    try:
        ref, shelter, key = order.reference, order.shelter.name, f"{order.id}:{new}"
        if new in SUPPORTER:
            t, b = SUPPORTER[new]; notify(order.user, CATEGORY.get(new, "orders"), t, f"Order {ref} for {shelter} {b}", f"/orders/{ref}", f"{key}:u")
        if new == "PAID": notify_provider(order.provider_id, "orders", "New paid order", f"{ref} for {shelter}", "/provider", f"{key}:p")
        if new in ("FULFILLMENT_IN_PROGRESS", "DELIVERED"):
            notify_shelter(order.shelter_id, "orders", "Food is on its way" if new == "FULFILLMENT_IN_PROGRESS" else "Please confirm what arrived", f"Order {ref}", f"/shelter/orders/{ref}", f"{key}:s")
        if new == "DISPUTED": notify_staff("disputes", "Order needs review", f"Order {ref}", f"/admin/orders/{ref}", key)
        if new == "SHELTER_RECEIVED" and note == "discrepancy": notify_staff("receipt", "Shelter reported a receipt problem", f"Order {ref}", f"/admin/orders/{ref}", key)
    except Exception as e: report(e, where="order_notifications")
