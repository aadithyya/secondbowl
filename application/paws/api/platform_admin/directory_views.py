"""Staff lists and detail pages for shelters, kitchens, food, photos and change requests, plus history, audit, email deliveries and jobs. All lists page the same way."""
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from assets import service as media
from assets.models import MediaAsset
from core import jobs
from core.models import AuditLog, audit
from core.pagination import paginate
from core.platform import get_config
from core.roles import IsAdminRole, IsOpsOrAdmin
from food.models import FoodListing, Suitability, criteria_status, orderability, valid_approval
from food.safety import required_gaps, risk_flags
from notifications.models import NotificationDelivery
from notifications.services import notify_provider, notify_shelter
from onboarding import documents
from onboarding.views import listing_json
from orders.services import OrderError
from providers.models import FoodProvider, ProviderChangeRequest
from shelters.models import Shelter, ShelterChangeRequest
from .operations_views import bad, fail
K = MediaAsset.Kind
def dt(x): return x
# ---- shelters
def shelter_row(s):
    return {"slug": s.slug, "name": s.name, "locality": s.locality, "district": s.district, "status": s.verification_status, "dog_count": s.dog_count, "demo": s.is_demo, "members": s.members.count(),
            "pending_changes": s.change_requests.filter(status="PENDING").exists(), "photos_pending": s.assets.filter(status="PENDING").count()}
class AdminShelters(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        q = request.query_params; qs = Shelter.objects.all().order_by("-id"); st = q.get("status", "PENDING")
        if st in ("PENDING", "VERIFIED", "REJECTED"): qs = qs.filter(verification_status=st)
        if q.get("demo") in ("0", "1"): qs = qs.filter(is_demo=(q["demo"] == "1"))
        term = (q.get("q") or "").strip()
        if term: qs = qs.filter(Q(name__icontains=term) | Q(locality__icontains=term) | Q(district__icontains=term) | Q(slug__icontains=term))
        return Response(paginate(request, qs, shelter_row))
class AdminShelterDetail(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request, slug):
        s = get_object_or_404(Shelter, slug=slug)
        return Response({**shelter_row(s), "description": s.description, "current_need": s.current_need, "receiving_hours": s.receiving_hours, "private_address": s.private_address, "private_phone": s.private_phone,
            "contact_email": s.contact_email, "delivery_instructions": s.delivery_instructions,
            "documents": [{"type": d.content_type, "url": f"/api/v1/admin/documents/{documents.sign(d.id)}/", "at": d.created_at} for d in s.documents.all()],
            "members": [{"username": m.user.username, "role": m.role} for m in s.members.select_related("user")],
            "verifications": [{"decision": v.decision, "notes": v.notes, "by": v.decided_by.username, "at": v.created_at} for v in s.verifications.select_related("decided_by").order_by("-id")],
            "change_requests": [{"id": c.id, "status": c.status, "changes": c.changes, "previous": c.previous, "notes": c.reviewer_notes, "at": c.created_at} for c in s.change_requests.order_by("-id")[:10]],
            "photos": {"cover": media.owner_view(K.SHELTER_COVER, s), "profile": media.owner_view(K.SHELTER_PROFILE, s)}, "orders": s.order_set.count()})
# ---- kitchens
def provider_row(p):
    return {"id": p.id, "name": p.name, "status": p.verification_status, "fssai_license": p.fssai_license, "methods": p.fulfillment_methods, "areas": p.service_areas, "members": p.members.count(),
            "listings": p.listings.count(), "pending_changes": p.change_requests.filter(status="PENDING").exists()}
class AdminProviders(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        q = request.query_params; qs = FoodProvider.objects.all().order_by("-id"); st = q.get("status", "PENDING")
        if st in ("PENDING", "VERIFIED", "REJECTED"): qs = qs.filter(verification_status=st)
        term = (q.get("q") or "").strip()
        if term: qs = qs.filter(Q(name__icontains=term) | Q(fssai_license__icontains=term))
        return Response(paginate(request, qs, provider_row))
class AdminProviderDetail(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request, pk):
        p = get_object_or_404(FoodProvider, pk=pk)
        return Response({**provider_row(p), "contact_phone": p.contact_phone, "contact_email": p.contact_email, "address": p.address, "business_details": p.business_details,
            "members": [{"username": m.user.username, "role": m.role} for m in p.members.select_related("user")],
            "verifications": [{"decision": v.decision, "notes": v.notes, "by": v.decided_by.username, "at": v.created_at} for v in p.verifications.select_related("decided_by").order_by("-id")],
            "change_requests": [{"id": c.id, "status": c.status, "changes": c.changes, "previous": c.previous, "notes": c.reviewer_notes, "at": c.created_at} for c in p.change_requests.order_by("-id")[:10]],
            "photos": {"profile": media.owner_view(K.PROVIDER_PROFILE, p)}, "recent_listings": [{"id": l.id, "name": l.name, "status": l.suitability_status} for l in p.listings.order_by("-id")[:8]]})
# ---- food
def food_row(l):
    return {"id": l.id, "name": l.name, "provider": l.provider.name, "provider_id": l.provider_id, "price_paise": l.price_paise, "quantity_label": l.quantity_label, "category": l.category, "status": l.suitability_status,
            "demo": l.is_demo, "paused": l.paused, "missing_info": required_gaps(l), "risk_flags": risk_flags(l.ingredients, l.seasoning),
            "orderable": orderability(l)[0], "ordering_reason": orderability(l)[1]}
class AdminFood(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        q = request.query_params; qs = FoodListing.objects.select_related("provider").order_by("-id"); st = q.get("status", Suitability.PENDING_REVIEW)
        if st in Suitability.values: qs = qs.filter(suitability_status=st)
        if q.get("provider"): qs = qs.filter(provider_id=q["provider"])
        if q.get("demo") in ("0", "1"): qs = qs.filter(is_demo=(q["demo"] == "1"))
        term = (q.get("q") or "").strip()
        if term: qs = qs.filter(Q(name__icontains=term) | Q(provider__name__icontains=term) | Q(ingredients__icontains=term))
        return Response(paginate(request, qs, food_row))
class AdminFoodDetail(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request, pk):
        l = get_object_or_404(FoodListing.objects.select_related("provider"), pk=pk); crit = criteria_status(); last = l.reviews.order_by("-id").first()
        return Response({**food_row(l), **listing_json(l), "provider_status": l.provider.verification_status,
            "reviews": [{"decision": r.decision, "notes": r.notes, "guidance": r.guidance_reference, "checklist": r.checklist, "provisional": r.provisional, "criteria_version": r.criteria_version, "by": r.reviewer.username, "at": r.created_at} for r in l.reviews.select_related("reviewer").order_by("-id")],
            "criteria": crit, "approval": {"current": bool(last and last.decision == Suitability.APPROVED), "provisional": bool(last and last.decision == Suitability.APPROVED and last.provisional), "valid": valid_approval(l, crit), "criteria_version": last.criteria_version if last else ""}})
# ---- photos
def _owner(a):
    if a.shelter_id: return f"Shelter: {a.shelter.name}"
    if a.listing_id: return f"Food: {a.listing.name}"
    if a.provider_id: return f"Kitchen: {a.provider.name}"
    return "Other"
def media_row(a):
    thumb = None
    if a.variants:
        v = media.public_urls(a) if a.public else media.private_urls(a)
        thumb = (v["urls"]["thumb"] if a.public else v["thumb"]) if v else None
    return {"id": str(a.id), "kind": a.kind, "status": a.status, "owner": _owner(a), "uploader": a.uploaded_by.username if a.uploaded_by else None, "thumb": thumb,
            "note": a.moderation_note, "at": a.created_at, "moderated_by": a.moderated_by.username if a.moderated_by else None}
class AdminMedia(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        q = request.query_params; public = [K.SHELTER_COVER, K.SHELTER_PROFILE, K.FOOD_PHOTO, K.PROVIDER_PROFILE]
        qs = MediaAsset.objects.filter(kind__in=public).select_related("shelter", "listing", "provider", "uploaded_by", "moderated_by").order_by("-created_at"); st = q.get("status", "PENDING")
        if st in ("PENDING", "APPROVED", "REJECTED", "REMOVED"): qs = qs.filter(status=st)
        if q.get("kind") in public: qs = qs.filter(kind=q["kind"])
        term = (q.get("q") or "").strip()
        if term: qs = qs.filter(Q(shelter__name__icontains=term) | Q(listing__name__icontains=term) | Q(provider__name__icontains=term) | Q(uploaded_by__username__icontains=term))
        return Response(paginate(request, qs, media_row))
def _media_action(fn):
    def post(self, request, pk):
        a = get_object_or_404(MediaAsset.objects.select_related("shelter", "listing", "provider", "uploaded_by"), pk=pk)
        try: fn(a, request)
        except OrderError as e: return fail(e)
        a.refresh_from_db(); return Response(media_row(a))
    return post
class MediaApprove(APIView):
    permission_classes = [IsOpsOrAdmin]; post = _media_action(lambda a, r: media.approve(a, r.user))
class MediaReject(APIView):
    permission_classes = [IsOpsOrAdmin]; post = _media_action(lambda a, r: media.reject(a, r.user, r.data.get("note")))
class MediaRemove(APIView):
    permission_classes = [IsOpsOrAdmin]; post = _media_action(lambda a, r: media.remove(a, r.user, r.data.get("note") or ""))
# ---- change requests to verified details
SHELTER_FIELDS = {"name", "locality", "district", "private_address", "private_phone"}; PROVIDER_FIELDS = {"name", "fssai_license"}
def cr_row(kind, c):
    subject = c.shelter if kind == "shelter" else c.provider
    return {"type": kind, "id": c.id, "subject": subject.name, "subject_ref": subject.slug if kind == "shelter" else subject.id, "changes": c.changes, "previous": c.previous, "status": c.status,
            "requested_by": c.requested_by.username, "notes": c.reviewer_notes, "at": c.created_at}
class ChangeRequests(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        t, st = request.query_params.get("type", "all"), request.query_params.get("status", "PENDING"); rows = []
        for kind, model, rel in (("shelter", ShelterChangeRequest, "shelter"), ("provider", ProviderChangeRequest, "provider")):
            if t in ("all", kind):
                qs = model.objects.select_related(rel, "requested_by"); qs = qs.filter(status=st) if st in ("PENDING", "APPROVED", "REJECTED") else qs
                rows += [cr_row(kind, c) for c in qs]
        rows.sort(key=lambda r: r["at"], reverse=True); return Response(paginate(request, rows, lambda r: r))
class ChangeRequestDecision(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, kind, pk):
        model, allowed = (ShelterChangeRequest, SHELTER_FIELDS) if kind == "shelter" else (ProviderChangeRequest, PROVIDER_FIELDS) if kind == "provider" else (None, None)
        if not model: return bad("bad_type", "Type must be shelter or provider", 404)
        c = get_object_or_404(model, pk=pk, status="PENDING"); dec = request.data.get("decision"); notes = (request.data.get("notes") or "").strip()[:500]
        if dec not in ("APPROVED", "REJECTED"): return bad("bad_decision", "Decision must be APPROVED or REJECTED")
        if dec == "REJECTED" and not notes: return bad("notes_required", "Say why the change was not approved")
        subject = c.shelter if kind == "shelter" else c.provider
        if dec == "APPROVED":
            for f, v in c.changes.items():
                if f in allowed: setattr(subject, f, v)
            subject.save()
        c.status, c.reviewer_notes, c.decided_by, c.decided_at = dec, notes, request.user, timezone.now(); c.save()
        audit(f"admin:{request.user.id}", f"{kind}.change_{dec.lower()}", f"{kind}:{getattr(subject, 'slug', subject.id)}", fields=list(c.changes))
        title = "Your change was approved" if dec == "APPROVED" else "Your change was not approved"
        (notify_shelter(subject.id, "profile_changes", title, notes or subject.name, "/shelter/profile", f"crd:shelter:{c.id}") if kind == "shelter" else notify_provider(subject.id, "profile_changes", title, notes or subject.name, "/provider/profile", f"crd:provider:{c.id}"))
        return Response(cr_row(kind, c))
# ---- history, audit, email deliveries, jobs
def audit_row(a): return {"at": a.created_at, "actor": a.actor, "action": a.action, "target": a.target, "detail": a.detail}
class History(APIView):
    """Everything that happened to one record, newest first. target looks like shelter:<slug>, provider:<id>, listing:<id>, order:<ref>, user:<id>, dispute:<id>."""
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        t = (request.query_params.get("target") or "").strip()
        if not t: return bad("bad_request", "Give a target")
        return Response(paginate(request, AuditLog.objects.filter(target=t).order_by("-id"), audit_row, 20))
class AuditList(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        q = request.query_params; qs = AuditLog.objects.all().order_by("-id")
        if q.get("actor"): qs = qs.filter(actor__icontains=q["actor"])
        if q.get("target"): qs = qs.filter(target__icontains=q["target"])
        term = (q.get("q") or "").strip()
        if term: qs = qs.filter(Q(action__icontains=term) | Q(target__icontains=term))
        return Response(paginate(request, qs, audit_row, 50))
def delivery_row(d): return {"id": d.id, "user": d.user.username, "category": d.category, "subject": d.subject, "status": d.status, "attempts": d.attempts, "last_error": d.last_error, "at": d.created_at, "sent_at": d.sent_at}
class Deliveries(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request):
        qs = NotificationDelivery.objects.select_related("user").order_by("-id"); st = request.query_params.get("status", "FAILED")
        if st in ("PENDING", "SENT", "FAILED"): qs = qs.filter(status=st)
        return Response(paginate(request, qs, delivery_row))
class DeliveryRetry(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, pk):
        d = get_object_or_404(NotificationDelivery, pk=pk, status="FAILED"); d.status, d.attempts, d.next_attempt_at = "PENDING", 0, timezone.now(); d.save()
        audit(f"admin:{request.user.id}", "delivery.retry", f"delivery:{d.id}"); return Response(delivery_row(d))
class Jobs(APIView):
    permission_classes = [IsAdminRole]
    def get(self, request): return Response(jobs.health())
class JobRunNow(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, name):
        if name not in jobs.JOBS: return bad("not_found", "No such job", 404)
        r = jobs.run_one(name); audit(f"admin:{request.user.id}", "job.run_now", f"job:{name}"); return Response({"name": name, "status": r.status, "detail": r.detail})
