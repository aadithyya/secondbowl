"""Order disputes: who may raise one, the message thread, status history, assignment, internal notes, and closing with a recorded action.
Closing is limited to operations and admin staff."""
from django.db import transaction
from django.utils import timezone
from core.models import audit
from core.roles import has_role
from .models import Dispute, DisputeAction, DisputeEvent, DisputeMessage, DisputeNote, Order
from .services import DISPUTABLE, OrderError, release_stock
CATEGORIES = {"MISSING_FOOD": "Missing food", "WRONG_QUANTITY": "Incorrect quantity", "DAMAGED_FOOD": "Damaged food", "FAILED_DELIVERY": "Failed delivery", "FOOD_QUALITY": "Food-quality concern",
              "PROVIDER_REJECTION": "Kitchen rejected the order", "SHELTER_RECEIVING": "Shelter receiving problem", "PAYMENT": "Payment problem", "OTHER": "Something else"}
BY_ROLE = {"supporter": ["MISSING_FOOD", "WRONG_QUANTITY", "DAMAGED_FOOD", "FAILED_DELIVERY", "FOOD_QUALITY", "PROVIDER_REJECTION", "PAYMENT", "OTHER"],
           "shelter": ["MISSING_FOOD", "WRONG_QUANTITY", "DAMAGED_FOOD", "FAILED_DELIVERY", "FOOD_QUALITY", "SHELTER_RECEIVING", "OTHER"],
           "provider": ["WRONG_QUANTITY", "FAILED_DELIVERY", "SHELTER_RECEIVING", "PAYMENT", "OTHER"], "staff": list(CATEGORIES)}
STATUS_OK = {c: set(DISPUTABLE) for c in CATEGORIES}
STATUS_OK["PAYMENT"] = {"PENDING_PAYMENT", "PAYMENT_FAILED", "PAID", "REFUND_PENDING"} | set(DISPUTABLE); STATUS_OK["PROVIDER_REJECTION"] = {"PROVIDER_REJECTED"}
ROLE_LABEL = {"supporter": "Supporter", "shelter": "Shelter", "provider": "Kitchen", "staff": "SecondBowl team"}
REFUNDABLE = {"PAID", "PROVIDER_REJECTED", "PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS"}
ACTION_KINDS = {"REFUND_STARTED": "Refund started", "KITCHEN_FOLLOW_UP": "Kitchen asked to follow up", "SHELTER_FOLLOW_UP": "Shelter asked to follow up", "NO_ACTION": "No further action"}
def is_staff(user): return has_role(user, "admin") or has_role(user, "operations")
def party_for(user, ref):
    """(order, role) for anyone allowed to see this order's disputes, else (None, None). A person who is several things gets the first that fits."""
    from providers.models import ProviderMember
    from shelters.models import ShelterMember
    o = Order.objects.select_related("shelter", "provider", "user").filter(reference=ref).first()
    if not o: return None, None
    if o.user_id == user.id: return o, "supporter"
    if ShelterMember.objects.filter(user=user, shelter_id=o.shelter_id).exists(): return o, "shelter"
    if ProviderMember.objects.filter(user=user, provider_id=o.provider_id).exists(): return o, "provider"
    if is_staff(user): return o, "staff"
    return None, None
def _event(d, actor, kind, frm="", to="", note=""): DisputeEvent.objects.create(dispute=d, actor=actor, kind=kind, from_status=frm, to_status=to, note=note[:200])
def _label(user, role): return f"{ROLE_LABEL[role]}: {user.username}"
def options(user, ref):
    o, role = party_for(user, ref)
    if not o: raise OrderError("not_found", "Order not found")
    open_ = o.disputes.exclude(status="RESOLVED").first()
    cats = [{"key": k, "label": CATEGORIES[k]} for k in BY_ROLE[role] if o.status in STATUS_OK[k]]
    return {"role": role, "order_status": o.status, "categories": cats, "open_dispute": open_.id if open_ else None, "can_open": bool(cats) and not open_,
            "disputes": [{"id": d.id, "category": CATEGORIES.get(d.category, d.category), "status": d.status, "at": d.created_at} for d in o.disputes.all().order_by("-id")]}
def _prepare(uploads):
    from assets import service as media
    return media.prepare_uploads(list(uploads), 3)
def _attach(msg, prepared, user):
    from assets import service as media
    from assets.models import MediaAsset
    for p in prepared: media.upload_private(MediaAsset.Kind.DISPUTE_ATTACHMENT, None, user, processed=p, dispute_message=msg)
def _participants(d, skip=None):
    from providers.models import ProviderMember
    from shelters.models import ShelterMember
    o = d.order; users = {o.user_id: o.user}
    for m in ShelterMember.objects.filter(shelter_id=o.shelter_id).select_related("user"): users[m.user_id] = m.user
    for m in ProviderMember.objects.filter(provider_id=o.provider_id).select_related("user"): users[m.user_id] = m.user
    return [u for i, u in users.items() if i != skip]
def _tell(d, title, body, skip=None, key="", staff=False, parties=True):
    from notifications.services import notify, notify_staff
    if parties:
        for u in _participants(d, skip): notify(u, "disputes", title, body, f"/disputes/{d.id}", f"{key}:u{u.id}" if key else "")
    if staff: notify_staff("disputes", title, body, f"/admin/disputes/{d.id}", f"{key}:s" if key else "")
@transaction.atomic
def open_dispute(user, ref, category, description, uploads=()):
    o, role = party_for(user, ref)
    if not o: raise OrderError("not_found", "Order not found")
    description = (description or "").strip()
    if category not in CATEGORIES or category not in BY_ROLE[role]: raise OrderError("bad_category", "Choose what went wrong from the list")
    if not 10 <= len(description) <= 1000: raise OrderError("bad_reason", "Please describe the problem in 10 to 1000 characters")
    prepared = _prepare(uploads); o = Order.objects.select_for_update().get(pk=o.pk)
    if o.status not in STATUS_OK[category]: raise OrderError("not_disputable", "This kind of problem can't be reported at this stage of the order")
    if o.disputes.exclude(status="RESOLVED").exists(): raise OrderError("already_open", "A problem is already open for this order. Add to that conversation instead.")
    d = Dispute.objects.create(order=o, opened_by=user, opened_by_role=role, category=category, reason=description[:500], status="OPEN")
    msg = DisputeMessage.objects.create(dispute=d, author=user, role=role, body=description); _attach(msg, prepared, user)
    _event(d, _label(user, role), "opened", to="OPEN", note=CATEGORIES[category])
    if o.status in DISPUTABLE: o.apply("DISPUTED", f"{role}:{user.id}", "dispute_opened")
    audit(f"{role}:{user.id}", "dispute.open", f"order:{o.reference}", dispute=d.id, category=category)
    _tell(d, "A problem was reported", f"Order {o.reference}: {CATEGORIES[category]}", skip=user.id, key=f"dispute:{d.id}:open", staff=True); return d
@transaction.atomic
def post_message(user, dispute_id, body, uploads=()):
    d = Dispute.objects.select_for_update().select_related("order").filter(pk=dispute_id).first()
    if not d: raise OrderError("not_found", "Report not found")
    o, role = party_for(user, d.order.reference)
    if not o: raise OrderError("not_found", "Report not found")
    body = (body or "").strip()
    if not 1 <= len(body) <= 2000: raise OrderError("bad_message", "Write a message of up to 2000 characters")
    if d.status == "RESOLVED" and role != "staff": raise OrderError("closed", "This report is closed. Open a new one if the problem continues.")
    prepared = _prepare(uploads); msg = DisputeMessage.objects.create(dispute=d, author=user, role=role, body=body); _attach(msg, prepared, user)
    if d.status == "WAITING" and role != "staff": _set(d, "IN_REVIEW", f"{ROLE_LABEL[role]}: {user.username}", "replied")
    d.save(); audit(f"{role}:{user.id}", "dispute.message", f"dispute:{d.id}")
    _tell(d, "New message about your order", f"Order {d.order.reference}", skip=user.id, key=f"dispute:{d.id}:msg:{msg.id}", staff=(role != "staff")); return msg
def _set(d, to, actor, note=""):
    frm = d.status; d.status = to; d.save(); _event(d, actor, "status", frm, to, note)
def _need_staff(user):
    if not is_staff(user): raise OrderError("forbidden", "Only SecondBowl staff can do that")
def _get(dispute_id, lock=True):
    qs = Dispute.objects.select_for_update() if lock else Dispute.objects; d = qs.select_related("order").filter(pk=dispute_id).first()
    if not d: raise OrderError("not_found", "Report not found")
    return d
@transaction.atomic
def assign(staff, dispute_id, assignee_id):
    _need_staff(staff); d = _get(dispute_id)
    if d.status == "RESOLVED": raise OrderError("closed", "This report is closed")
    from django.contrib.auth import get_user_model
    a = get_user_model().objects.filter(pk=assignee_id, is_active=True).first()
    if not a or not is_staff(a): raise OrderError("bad_assignee", "Choose an active operations or admin user")
    d.assigned_to = a; d.save(); _event(d, _label(staff, "staff"), "assigned", note=a.username)
    if d.status == "OPEN": _set(d, "IN_REVIEW", _label(staff, "staff"), "picked up")
    audit(f"staff:{staff.id}", "dispute.assign", f"dispute:{d.id}", to=a.username)
    from notifications.services import notify
    if a.id != staff.id: notify(a, "disputes", "A dispute was assigned to you", f"Order {d.order.reference}", f"/admin/disputes/{d.id}", f"dispute:{d.id}:assign:{a.id}")
    return d
@transaction.atomic
def set_status(staff, dispute_id, status, note=""):
    _need_staff(staff); d = _get(dispute_id)
    if status not in ("OPEN", "IN_REVIEW", "WAITING") or d.status == "RESOLVED": raise OrderError("bad_status", "Choose open, in review or waiting for a reply (a closed report cannot be reopened)")
    if status != d.status: _set(d, status, _label(staff, "staff"), (note or "")[:200])
    audit(f"staff:{staff.id}", "dispute.status", f"dispute:{d.id}", status=status)
    if status == "WAITING": _tell(d, "We need more information", f"Order {d.order.reference}: please reply", key=f"dispute:{d.id}:waiting:{d.updated_at.timestamp()}")
    return d
@transaction.atomic
def add_note(staff, dispute_id, body):
    _need_staff(staff); d = _get(dispute_id, lock=False); body = (body or "").strip()
    if not 1 <= len(body) <= 2000: raise OrderError("bad_message", "Write a note of up to 2000 characters")
    n = DisputeNote.objects.create(dispute=d, author=staff, body=body); audit(f"staff:{staff.id}", "dispute.note", f"dispute:{d.id}"); return n
@transaction.atomic
def resolve(staff, dispute_id, outcome, reason, action_kind="", action_notes="", amount_paise=None):
    _need_staff(staff); d = _get(dispute_id); reason = (reason or "").strip()
    if d.status == "RESOLVED": raise OrderError("closed", "This report is already closed")
    if outcome not in ("REFUND", "COMPLETE"): raise OrderError("bad_resolution", "Choose refund or close without refund")
    if not reason: raise OrderError("notes_required", "Write the reason for the decision")
    if amount_paise is not None and (not isinstance(amount_paise, int) or isinstance(amount_paise, bool) or amount_paise < 0): raise OrderError("bad_amount", "The refund amount must be a whole number of paise")
    o = Order.objects.select_for_update().get(pk=d.order_id)
    if amount_paise is not None and amount_paise > o.total_paise: raise OrderError("bad_amount", "The refund can't be more than the order total")
    if outcome == "REFUND":
        delivered = o.events.filter(to_status="DELIVERED").exists()
        if o.status == "DISPUTED" or o.status in REFUNDABLE:
            was_rejected = o.status == "PROVIDER_REJECTED"; o.apply("REFUND_PENDING", f"staff:{staff.id}", reason[:180])
            if not delivered and not was_rejected: release_stock(o)
        elif o.status != "REFUND_PENDING": raise OrderError("not_refundable", "A refund can't start from this order's status. Close it without a refund, or handle it on the order page.")
        kind = action_kind if action_kind in ACTION_KINDS else "REFUND_STARTED"
    else:
        if o.status == "DISPUTED": o.apply("COMPLETED", f"staff:{staff.id}", reason[:180])
        kind = action_kind if action_kind in ACTION_KINDS else "NO_ACTION"
    DisputeAction.objects.create(dispute=d, kind=kind, notes=(action_notes or "")[:500], amount_paise=amount_paise, created_by=staff)
    d.resolution, d.notes, d.resolved_by, d.resolved_at = outcome, reason[:500], staff, timezone.now(); _set(d, "RESOLVED", _label(staff, "staff"), reason[:200])
    audit(f"staff:{staff.id}", "dispute.resolve", f"order:{o.reference}", dispute=d.id, outcome=outcome)
    _tell(d, "Your report was resolved", f"Order {o.reference}: {reason[:120]}", key=f"dispute:{d.id}:resolved"); return d
def record_refund_paid(admin, order, note):
    """Called when staff mark a refund as paid, so the dispute's record shows it."""
    d = Dispute.objects.filter(order=order, resolution="REFUND").order_by("-id").first()
    if d: DisputeAction.objects.create(dispute=d, kind="REFUND_STARTED", notes=f"Refund paid: {note}"[:500], created_by=admin); _event(d, _label(admin, "staff"), "refund_paid", note=note[:200])
# ---- presentation
def _files(m):
    from assets import service as media
    return [media.private_urls(a) for a in m.assets.all() if a.variants]
def dispute_json(d, user, role, detail=False):
    staff = role == "staff"; o = d.order
    base = {"id": d.id, "order": o.reference, "order_status": o.status, "shelter": o.shelter.name, "provider": o.provider.name, "category": d.category, "category_label": CATEGORIES.get(d.category, d.category),
            "status": d.status, "opened_by_role": ROLE_LABEL.get(d.opened_by_role, d.opened_by_role), "opened_at": d.created_at, "updated_at": d.updated_at, "resolution": d.resolution, "resolution_reason": d.notes if d.status == "RESOLVED" else "",
            "assigned_to": d.assigned_to.username if (staff and d.assigned_to) else (None if not d.assigned_to else "SecondBowl team"), "message_count": d.messages.count()}
    if staff: base["supporter"] = o.user.username
    if not detail: return base
    base["messages"] = [{"id": m.id, "role": ROLE_LABEL.get(m.role, m.role), "mine": m.author_id == user.id, "author": m.author.username if staff else None, "body": m.body, "at": m.created_at, "files": _files(m)} for m in d.messages.select_related("author")]
    base["history"] = [{"kind": e.kind, "from": e.from_status, "to": e.to_status, "note": e.note if (staff or e.kind in ("opened", "status", "resolved")) else "", "actor": e.actor if staff else e.actor.split(":")[0], "at": e.created_at} for e in d.events.all()]
    base["actions"] = [{"kind": a.kind, "label": ACTION_KINDS.get(a.kind, a.kind), "notes": a.notes, "amount_paise": a.amount_paise, "at": a.created_at} for a in d.actions.all()]
    base["can_reply"] = d.status != "RESOLVED" or staff
    if staff: base["internal_notes"] = [{"id": n.id, "author": n.author.username, "body": n.body, "at": n.created_at} for n in d.internal_notes.select_related("author")]
    return base
