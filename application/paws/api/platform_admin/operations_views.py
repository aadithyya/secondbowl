from collections import Counter
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from assets.models import MediaAsset
from core import jobs
from core.models import AuditLog, PlatformSetting, audit
from core.pagination import paginate
from core.platform import defaults, get_config, validate_config
from core.roles import IsAdminRole, IsOpsOrAdmin
from integrations import base as integrations
from food.models import FoodCriteriaSignoff, FoodListing, Suitability, criteria_status
from notifications.models import NotificationDelivery
from orders import disputes as dsvc, services
from orders.models import Dispute, Order, OrderEvent, Payment
from orders.services import OrderError
from orders.views import order_json
from providers.models import FoodProvider, ProviderChangeRequest, ProviderMember
from receipts.models import FeedingReport, ShelterReceipt
from shelters.models import Shelter, ShelterChangeRequest, ShelterMember
U = get_user_model()
def bad(code, msg, status=400): return Response({"code": code, "message": msg}, status=status)
def fail(e): return bad(e.code, e.message, 404 if e.code == "not_found" else (403 if e.code == "forbidden" else 400))
UNPAID = ["DRAFT", "PENDING_PAYMENT", "PAYMENT_FAILED", "CANCELLED"]
class Overview(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        paid = Order.objects.exclude(status__in=UNPAID); now = timezone.now(); since = now - timedelta(days=13)
        per_day = Counter(d.date().isoformat() for d in paid.filter(created_at__gte=since).values_list("created_at", flat=True))
        series = [{"day": (since.date() + timedelta(days=i)).isoformat(), "orders": per_day.get((since.date() + timedelta(days=i)).isoformat(), 0)} for i in range(14)]
        delivered = {e.order_id: e.created_at for e in OrderEvent.objects.filter(to_status="DELIVERED").order_by("-id")[:200]}
        paid_at = {e.order_id: e.created_at for e in OrderEvent.objects.filter(to_status="PAID", order_id__in=list(delivered))}
        hrs = [(delivered[i] - paid_at[i]).total_seconds() / 3600 for i in delivered if i in paid_at]
        n_delivered = OrderEvent.objects.filter(to_status="DELIVERED").values("order_id").distinct().count(); receipts, reports = ShelterReceipt.objects.count(), FeedingReport.objects.count()
        open_d = Dispute.objects.exclude(status="RESOLVED")
        return Response({
            "queues": {"shelters": Shelter.objects.filter(verification_status="PENDING").count(), "providers": FoodProvider.objects.filter(verification_status="PENDING").count(),
                       "change_requests": ShelterChangeRequest.objects.filter(status="PENDING").count() + ProviderChangeRequest.objects.filter(status="PENDING").count(),
                       "food": FoodListing.objects.filter(suitability_status=Suitability.PENDING_REVIEW).count(), "media": MediaAsset.objects.filter(status="PENDING").count(),
                       "disputes": open_d.count(), "disputes_unassigned": open_d.filter(assigned_to__isnull=True).count(),
                       "orders_waiting_for_kitchen": Order.objects.filter(status="PAID").count(), "failed_payments": Order.objects.filter(status="PAYMENT_FAILED").count(),
                       "stuck_payments": Order.objects.filter(status="PENDING_PAYMENT", created_at__lt=now - timedelta(minutes=10)).count(),
                       "refunds_pending": Order.objects.filter(status="REFUND_PENDING").count(), "receipt_problems": ShelterReceipt.objects.filter(has_discrepancy=True).count(),
                       "failed_emails": NotificationDelivery.objects.filter(status="FAILED").count()},
            "totals": {"orders_paid": paid.count(), "paid_value_paise": paid.aggregate(s=Sum("total_paise"))["s"] or 0, "receipts_confirmed": receipts, "feeding_reports": reports,
                       "receipt_rate": round(receipts / n_delivered, 2) if n_delivered else None, "report_rate": round(reports / receipts, 2) if receipts else None,
                       "avg_hours_paid_to_delivered": round(sum(hrs) / len(hrs), 1) if hrs else None},
            "by_status": dict(Order.objects.exclude(status="DRAFT").values_list("status").annotate(n=Count("id"))), "series": series, "jobs": jobs.health(), "food_criteria": criteria_status()})
def row(o): return {"reference": o.reference, "status": o.status, "shelter": o.shelter.name, "provider": o.provider.name, "supporter": o.user.username,
                    "method": o.fulfillment_method, "total_paise": o.total_paise, "created_at": o.created_at}
class AdminOrders(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        qs = Order.objects.exclude(status="DRAFT").select_related("shelter", "provider", "user"); st = request.query_params.get("status"); q = (request.query_params.get("q") or "").strip()
        if st: qs = qs.filter(status=st)
        if request.query_params.get("problem") == "1": qs = qs.filter(shelter_receipt__has_discrepancy=True)
        if request.query_params.get("shelter"): qs = qs.filter(shelter__slug=request.query_params["shelter"])
        if request.query_params.get("provider"): qs = qs.filter(provider_id=request.query_params["provider"])
        if q: qs = qs.filter(Q(reference__icontains=q) | Q(shelter__name__icontains=q) | Q(user__username__icontains=q) | Q(provider__name__icontains=q))
        return Response(paginate(request, qs.order_by("-id"), row))
class AdminOrderDetail(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request, ref):
        o = get_object_or_404(Order.objects.select_related("shelter", "provider", "user"), reference=ref)
        d = order_json(o, provider_view=(o.fulfillment_method == "MANUAL")); d["supporter"] = o.user.username
        d["events_full"] = [{"from": e.from_status, "to": e.to_status, "actor": e.actor, "note": e.note, "at": e.created_at} for e in o.events.all()]
        d["payments"] = [{"gateway": p.gateway, "ref": p.gateway_ref, "amount_paise": p.amount_paise, "at": p.created_at} for p in o.payments.all()]
        d["disputes"] = [{"id": x.id, "status": x.status, "category": dsvc.CATEGORIES.get(x.category, x.category), "reason": x.reason, "resolution": x.resolution, "notes": x.notes, "at": x.created_at} for x in o.disputes.all()]
        return Response(d)
class StartRefund(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, ref):
        try: services.start_refund(request.user, ref, request.data.get("note"))
        except OrderError as e: return fail(e)
        return Response({"ok": True})
class MarkRefunded(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, ref):
        try: services.mark_refunded(request.user, ref, request.data.get("note"))
        except OrderError as e: return fail(e)
        return Response({"ok": True})
# ---- disputes (staff side of orders/disputes.py)
class StaffOpenDispute(APIView):
    permission_classes = [IsOpsOrAdmin]
    def post(self, request, ref):
        try: d = dsvc.open_dispute(request.user, ref, request.data.get("category") or "OTHER", request.data.get("description") or request.data.get("reason"))
        except OrderError as e: return fail(e)
        return Response({"ok": True, "id": d.id}, status=201)
def _dj(d, user, detail=False): return dsvc.dispute_json(d, user, "staff", detail)
def _dqs(): return Dispute.objects.select_related("order", "order__shelter", "order__provider", "order__user", "assigned_to")
class AdminDisputes(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        q = request.query_params; qs = _dqs().order_by("-updated_at"); st = q.get("status", "open")
        qs = qs.exclude(status="RESOLVED") if st == "open" else qs.filter(status="RESOLVED") if st == "closed" else qs.filter(status=st) if st in ("OPEN", "IN_REVIEW", "WAITING", "RESOLVED") else qs
        if q.get("category") in dsvc.CATEGORIES: qs = qs.filter(category=q["category"])
        a = q.get("assigned")
        if a == "me": qs = qs.filter(assigned_to=request.user)
        elif a == "none": qs = qs.filter(assigned_to__isnull=True)
        term = (q.get("q") or "").strip()
        if term: qs = qs.filter(Q(order__reference__icontains=term) | Q(order__shelter__name__icontains=term) | Q(order__user__username__icontains=term))
        return Response(paginate(request, qs, lambda d: _dj(d, request.user)))
class AdminDisputeDetail(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request, pk): return Response(_dj(get_object_or_404(_dqs(), pk=pk), request.user, True))
def _staff_action(fn):
    def post(self, request, pk):
        try: fn(request, pk)
        except OrderError as e: return fail(e)
        return Response(_dj(get_object_or_404(_dqs(), pk=pk), request.user, True))
    return post
class AssignDispute(APIView):
    permission_classes = [IsOpsOrAdmin]
    post = _staff_action(lambda r, pk: dsvc.assign(r.user, pk, r.user.id if r.data.get("user_id") in (None, "me") else r.data.get("user_id")))
class DisputeStatus(APIView):
    permission_classes = [IsOpsOrAdmin]
    post = _staff_action(lambda r, pk: dsvc.set_status(r.user, pk, r.data.get("status"), r.data.get("note")))
class DisputeNoteView(APIView):
    permission_classes = [IsOpsOrAdmin]
    post = _staff_action(lambda r, pk: dsvc.add_note(r.user, pk, r.data.get("body")))
class ResolveDispute(APIView):
    permission_classes = [IsOpsOrAdmin]          # operations staff may close disputes; ordinary users never can
    post = _staff_action(lambda r, pk: dsvc.resolve(r.user, pk, r.data.get("outcome"), r.data.get("reason"), r.data.get("action_kind", ""), r.data.get("action_notes", ""), r.data.get("amount_paise")))
class AdminStaff(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        from notifications.services import staff_users
        return Response([{"id": u.id, "username": u.username} for u in staff_users().order_by("username")])
class Payments(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        view = request.query_params.get("view", "stuck"); cutoff = timezone.now() - timedelta(minutes=10); base = Order.objects.select_related("shelter", "provider", "user")
        if view == "recent":
            return Response(paginate(request, Payment.objects.select_related("order").order_by("-id"), lambda p: {"order": p.order.reference, "gateway": p.gateway, "ref": p.gateway_ref, "amount_paise": p.amount_paise, "at": p.created_at}))
        if view == "alerts":
            return Response(paginate(request, AuditLog.objects.filter(action__in=["webhook.bad_signature", "payment.amount_mismatch"]).order_by("-id"), lambda a: {"at": a.created_at, "action": a.action, "target": a.target, "detail": a.detail}))
        qs = base.filter(status="PAYMENT_FAILED") if view == "failed" else base.filter(status="PENDING_PAYMENT", created_at__lt=cutoff)
        return Response(paginate(request, qs.order_by("-id"), row))
# ---- users
def user_json(u):
    return {"id": u.id, "username": u.username, "email": u.email, "is_active": u.is_active, "is_superuser": u.is_superuser, "joined": u.date_joined,
            "roles": sorted(u.groups.values_list("name", flat=True)), "shelters": list(ShelterMember.objects.filter(user=u).values_list("shelter__slug", flat=True)),
            "providers": [{"id": m.provider_id, "name": m.provider.name} for m in ProviderMember.objects.filter(user=u).select_related("provider")]}
class AdminUsers(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        qs = U.objects.all(); q = (request.query_params.get("q") or "").strip(); role = request.query_params.get("role"); act = request.query_params.get("active")
        if q: qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))
        if role in ("admin", "operations"): qs = qs.filter(groups__name=role)
        elif role == "shelter": qs = qs.filter(id__in=ShelterMember.objects.values("user_id"))
        elif role == "kitchen": qs = qs.filter(id__in=ProviderMember.objects.values("user_id"))
        if act in ("0", "1"): qs = qs.filter(is_active=(act == "1"))
        return Response(paginate(request, qs.order_by("-id"), user_json))
class AdminUserDetail(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request, pk):
        u = get_object_or_404(U, pk=pk)
        return Response({**user_json(u), "orders": Order.objects.filter(user=u).count(), "disputes_opened": Dispute.objects.filter(opened_by=u).count(), "last_orders": [row(o) for o in Order.objects.filter(user=u).select_related("shelter", "provider", "user").order_by("-id")[:5]]})
class UserRoles(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, pk):
        role, action, t = request.data.get("role"), request.data.get("action"), get_object_or_404(U, pk=pk)
        if role not in ("operations", "admin") or action not in ("add", "remove"): return bad("bad_request", "Choose a role (operations or admin) and add or remove")
        if role == "admin" and not request.user.is_superuser: return bad("superuser_only", "Only a superuser can change the admin role", 403)
        if role == "admin" and action == "remove" and t == request.user: return bad("self", "You cannot remove your own admin role")
        g, _ = Group.objects.get_or_create(name=role)
        if action == "add": t.groups.add(g); t.is_staff = True; t.save(update_fields=["is_staff"])
        else: t.groups.remove(g)
        audit(f"admin:{request.user.id}", f"user.role_{action}", f"user:{t.id}", role=role); return Response(user_json(t))
class UserLinks(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, pk):
        t, action, d = get_object_or_404(U, pk=pk), request.data.get("action"), request.data
        if action not in ("add", "remove"): return bad("bad_request", "Choose add or remove")
        if d.get("shelter_slug"):
            s = get_object_or_404(Shelter, slug=d["shelter_slug"])
            ShelterMember.objects.get_or_create(user=t, shelter=s) if action == "add" else ShelterMember.objects.filter(user=t, shelter=s).delete(); target = f"shelter:{s.slug}"
        elif d.get("provider_id"):
            p = get_object_or_404(FoodProvider, pk=d["provider_id"])
            ProviderMember.objects.get_or_create(user=t, provider=p) if action == "add" else ProviderMember.objects.filter(user=t, provider=p).delete(); target = f"provider:{p.id}"
        else: return bad("bad_request", "Give a shelter slug or a kitchen id")
        audit(f"admin:{request.user.id}", f"user.link_{action}", f"user:{t.id}", to=target); return Response(user_json(t))
class UserActive(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, pk):
        t, active = get_object_or_404(U, pk=pk), request.data.get("active")
        if not isinstance(active, bool): return bad("bad_request", "active must be true or false")
        if t == request.user: return bad("self", "You cannot deactivate your own account")
        if t.is_superuser and not request.user.is_superuser: return bad("superuser_only", "Only a superuser can change a superuser", 403)
        t.is_active = active; t.save(update_fields=["is_active"]); audit(f"admin:{request.user.id}", "user.active", f"user:{t.id}", active=active); return Response(user_json(t))
class Integrations(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        d = integrations.describe(); d["kitchens"] = [{"id": p.id, "name": p.name, "adapter": "manual", "methods": p.fulfillment_methods, "verification_status": p.verification_status} for p in FoodProvider.objects.all()]; return Response(d)
class PlatformConfig(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request): return Response({"config": get_config(), "defaults": defaults()})
    def put(self, request):
        clean, err = validate_config(request.data)
        if err: return bad("bad_config", err)
        old = get_config()
        for k, v in clean.items(): PlatformSetting.objects.update_or_create(key=k, defaults={"value": v})
        audit(f"admin:{request.user.id}", "config.update", "platform", old={k: old[k] for k in clean}, new=clean); return Response({"config": get_config(), "defaults": defaults()})
# ---- account deletion requests
from django.contrib.auth.hashers import make_password
from accounts.models import DeletionRequest
from notifications.models import Notification
from orders.models import Order as _Order
from shelters.models import SavedShelter
class DeletionRequests(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        return Response([{"id": d.id, "username": d.user.username, "note": d.note, "at": d.created_at} for d in DeletionRequest.objects.filter(status="PENDING").select_related("user")])
class ProcessDeletion(APIView):
    """Anonymises the account. Orders stay for financial records, with the person's name removed from them."""
    permission_classes = [IsAdminRole]
    def post(self, request, pk):
        from django.db import transaction
        d = get_object_or_404(DeletionRequest, pk=pk, status="PENDING"); u = d.user
        if u.is_superuser or u.groups.exists(): return bad("staff_account", "Remove this person's staff roles first")
        busy = _Order.objects.filter(user=u).exclude(status__in=["COMPLETED", "CANCELLED", "REFUNDED", "FEEDING_REPORTED", "PAYMENT_FAILED"]).count()
        if busy: return bad("active_orders", f"{busy} order(s) are still in progress. Finish or cancel them first.")
        with transaction.atomic():
            SavedShelter.objects.filter(user=u).delete(); Notification.objects.filter(user=u).delete(); ShelterMember.objects.filter(user=u).delete(); ProviderMember.objects.filter(user=u).delete()
            u.username = f"deleted-{u.id}"; u.email = ""; u.password = make_password(None); u.is_active = False; u.save()
            d.status, d.processed_at = "DONE", timezone.now(); d.save(); audit(f"admin:{request.user.id}", "account.anonymised", f"user:{u.id}")
        return Response({"ok": True})

# ---- food-safety criteria sign-off: its own endpoint, superuser only. The settings screen and ordinary approvals cannot do this.
def _signoff_json(s): return {"id": s.id, "version": s.version, "signed_by_name": s.signed_by_name, "qualification": s.qualification, "reference": s.reference, "notes": s.notes,
    "recorded_by": s.recorded_by.username, "at": s.created_at, "is_active": s.is_active,
    "status": "active" if s.is_active and not s.revoked_at else "revoked" if s.revoked_at else "superseded",
    "revoked_at": s.revoked_at, "revoked_reason": s.revoked_reason}
class FoodCriteria(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        return Response({"status": criteria_status(), "can_change": bool(request.user.is_superuser), "history": [_signoff_json(s) for s in FoodCriteriaSignoff.objects.select_related("recorded_by").order_by("-id")[:20]]})
    def post(self, request):
        if not request.user.is_superuser: return bad("superuser_only", "Only a superuser can record the sign-off of the food-safety criteria", 403)
        d = request.data; f = {k: str(d.get(k) or "").strip() for k in ("version", "signed_by_name", "qualification", "reference")}
        if not all(f.values()): return bad("missing_fields", "Give the version, who signed it off, their qualification, and where the signed criteria are kept")
        if f["version"].lower() in ("draft", "draft-unreviewed", "unsigned-draft") or len(f["version"]) > 40: return bad("bad_version", "Give the signed criteria a real version name (up to 40 characters)")
        if FoodCriteriaSignoff.objects.filter(version=f["version"]).exists(): return bad("version_used", "That version already has a sign-off record. Use a new version name if the criteria changed.")
        # The partial unique constraint is the final concurrency guard. The
        # transaction makes superseding + inserting the new active row atomic.
        try:
            with transaction.atomic():
                active = FoodCriteriaSignoff.objects.select_for_update().filter(is_active=True, revoked_at__isnull=True).first()
                if active:
                    active.is_active = False
                    active.save(update_fields=["is_active"])
                s = FoodCriteriaSignoff.objects.create(
                    **{k: v[:200] for k, v in f.items()},
                    notes=str(d.get("notes") or "").strip()[:500],
                    recorded_by=request.user,
                    is_active=True,
                )
        except IntegrityError:
            return bad("signoff_conflict", "Another criteria sign-off was recorded at the same time. Refresh and review the current sign-off before retrying.", 409)
        audit(f"admin:{request.user.id}", "food_criteria.signed_off", "platform", version=s.version, by=s.signed_by_name)
        from notifications.services import notify_staff
        notify_staff("food_approval", "Food-safety criteria signed off", f"Version {s.version}. Listings approved under older criteria need a new review.", "/admin/food", f"signoff:{s.id}")
        return Response({"status": criteria_status()}, status=201)
class FoodCriteriaRevoke(APIView):
    permission_classes = [IsOpsOrAdmin]
    def post(self, request):
        if not request.user.is_superuser: return bad("superuser_only", "Only a superuser can revoke the sign-off", 403)
        reason = str(request.data.get("reason") or "").strip()
        if not reason: return bad("notes_required", "Say why the sign-off is being revoked")
        with transaction.atomic():
            s = FoodCriteriaSignoff.objects.select_for_update().filter(is_active=True, revoked_at__isnull=True).first()
            if not s: return bad("none_active", "There is no active sign-off")
            s.is_active = False
            s.revoked_at, s.revoked_by, s.revoked_reason = timezone.now(), request.user, reason[:300]
            s.save(update_fields=["is_active", "revoked_at", "revoked_by", "revoked_reason"])
        audit(f"admin:{request.user.id}", "food_criteria.revoked", "platform", version=s.version)
        from notifications.services import notify_staff
        notify_staff("food_approval", "Food-safety sign-off revoked", "No food can be ordered until criteria are signed off again.", "/admin/food", f"revoke:{s.id}")
        return Response({"status": criteria_status()})
