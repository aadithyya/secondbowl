"""Shelter portal API: profile, verified-detail change requests, photos, representatives."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import get_object_or_404
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from assets import service as media
from assets.models import MediaAsset
from core.models import audit
from notifications.services import notify, notify_staff
from orders.services import OrderError
from .models import Shelter, ShelterChangeRequest, ShelterMember
DIRECT = {"description": 600, "current_need": 200, "receiving_hours": 120, "delivery_instructions": 500, "contact_email": 120}   # editable at once, even when verified
SENSITIVE = {"name": 120, "locality": 80, "district": 60, "private_address": 400, "private_phone": 30}                              # verified details: a change goes to review
def bad(code, msg, status=400): return Response({"code": code, "message": msg}, status=status)
def portal_json(s, user=None):
    m = ShelterMember.objects.filter(shelter=s, user=user).first() if user else None
    pc = s.change_requests.filter(status="PENDING").first(); last = s.change_requests.exclude(status="PENDING").order_by("-id").first()
    return {"slug": s.slug, "name": s.name, "verification_status": s.verification_status, "locality": s.locality, "district": s.district, "description": s.description, "current_need": s.current_need,
            "receiving_hours": s.receiving_hours, "dog_count": s.dog_count, "contact_email": s.contact_email, "delivery_instructions": s.delivery_instructions, "private_phone": s.private_phone,
            "private_address": s.private_address, "role": m.role if m else None,
            "photos": {"cover": media.owner_view(MediaAsset.Kind.SHELTER_COVER, s), "profile": media.owner_view(MediaAsset.Kind.SHELTER_PROFILE, s)},
            "pending_change": pc and {"id": pc.id, "changes": pc.changes, "previous": pc.previous, "at": pc.created_at},
            "last_decision": last and {"status": last.status, "notes": last.reviewer_notes, "at": last.decided_at}}
def mine(request, slug):
    s = get_object_or_404(Shelter, slug=slug, members__user=request.user); return s, ShelterMember.objects.get(shelter=s, user=request.user)
def members_json(s): return [{"user_id": m.user_id, "username": m.user.username, "role": m.role} for m in ShelterMember.objects.filter(shelter=s).select_related("user").order_by("id")]
class MyShelters(APIView):
    def get(self, request): return Response([portal_json(s, request.user) for s in Shelter.objects.filter(members__user=request.user)])
class ShelterProfile(APIView):
    parser_classes = [JSONParser]
    def get(self, request, slug):
        s, _ = mine(request, slug); return Response({**portal_json(s, request.user), "members": members_json(s)})
    def patch(self, request, slug):
        s, m = mine(request, slug); d = request.data; changed = []
        for f, n in DIRECT.items():
            if f in d:
                v = d[f].strip() if isinstance(d[f], str) else None
                if v is None or len(v) > n: return bad("bad_field", f"{f} must be text up to {n} characters")
                if f == "contact_email" and v:
                    try: validate_email(v)
                    except ValidationError: return bad("bad_email", "That email address does not look right")
                setattr(s, f, v); changed.append(f)
        if "dog_count" in d:
            v = d["dog_count"]
            if v is not None and (not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 5000): return bad("bad_field", "dog_count must be a whole number")
            s.dog_count = v; changed.append("dog_count")
        sens = {}
        for f, n in SENSITIVE.items():
            if f in d:
                v = d[f].strip() if isinstance(d[f], str) else ""
                if not v or len(v) > n: return bad("bad_field", f"{f} can't be empty and must be up to {n} characters")
                if v != getattr(s, f): sens[f] = v
        note = ""
        if sens:
            if s.verification_status == "VERIFIED":
                if m.role != "owner": return bad("owner_only", "Only an owner can ask to change verified details", 403)
                cr = s.change_requests.filter(status="PENDING").first() or ShelterChangeRequest(shelter=s, requested_by=request.user)
                cr.changes = {**cr.changes, **sens}; cr.previous = {k: getattr(s, k) for k in cr.changes}; cr.requested_by = request.user; cr.save()   # the live details stay as they were
                audit(f"user:{request.user.id}", "shelter.change_requested", f"shelter:{s.slug}", fields=list(cr.changes))
                notify_staff("profile_changes", "Verified shelter details to review", s.name, "/admin/change-requests", f"cr:shelter:{cr.id}:{len(cr.changes)}"); note = "sent for review"
            else:
                for f, v in sens.items(): setattr(s, f, v); changed.append(f)
        s.save(); audit(f"user:{request.user.id}", "shelter.profile_update", f"shelter:{s.slug}", fields=changed)
        return Response({**portal_json(s, request.user), "members": members_json(s), "note": note})
    def delete(self, request, slug):
        """Withdraw a pending change request."""
        s, m = mine(request, slug); s.change_requests.filter(status="PENDING").delete(); audit(f"user:{request.user.id}", "shelter.change_withdrawn", f"shelter:{s.slug}")
        return Response({**portal_json(s, request.user), "members": members_json(s)})
KINDS = {"cover": MediaAsset.Kind.SHELTER_COVER, "profile": MediaAsset.Kind.SHELTER_PROFILE}
class ShelterPhoto(APIView):
    parser_classes = [MultiPartParser]; throttle_classes, throttle_scope = [ScopedRateThrottle], "uploads"
    def post(self, request, slug):
        s, _ = mine(request, slug); f = request.FILES.get("photo"); kind = KINDS.get(request.data.get("kind", "cover"))
        if not f or not kind: return bad("photo_required", "Choose a photo and say whether it is the cover or the profile picture")
        try: media.upload_public(kind, f, request.user, s)
        except OrderError as e: return bad(e.code, e.message)
        return Response(portal_json(s, request.user))
    def delete(self, request, slug):
        s, _ = mine(request, slug); kind = KINDS.get(request.query_params.get("kind", "cover"))
        if not kind: return bad("bad_kind", "kind must be cover or profile")
        media.delete_slot(kind, s, request.user); return Response(portal_json(s, request.user))
class ShelterMembers(APIView):
    parser_classes = [JSONParser]
    def get(self, request, slug): s, _ = mine(request, slug); return Response(members_json(s))
    def post(self, request, slug):
        s, m = mine(request, slug)
        if m.role != "owner": return bad("owner_only", "Only an owner can add representatives", 403)
        role = request.data.get("role", "representative")
        if role not in ("owner", "representative"): return bad("bad_role", "Role must be owner or representative")
        u = get_user_model().objects.filter(username__iexact=(request.data.get("username") or "").strip(), is_active=True).first()
        if not u: return bad("no_such_user", "No active SecondBowl account has that username. Ask them to register first.")
        ShelterMember.objects.update_or_create(shelter=s, user=u, defaults={"role": role}); audit(f"user:{request.user.id}", "shelter.member_add", f"shelter:{s.slug}", user=u.username, role=role)
        notify(u, "profile_changes", "You were added to a shelter", f"You can now manage {s.name} as {role}.", "/shelter", f"member:{s.id}:{u.id}:{role}"); return Response(members_json(s), status=201)
class ShelterMemberRemove(APIView):
    def delete(self, request, slug, user_id):
        s, m = mine(request, slug)
        if m.role != "owner": return bad("owner_only", "Only an owner can remove people", 403)
        target = get_object_or_404(ShelterMember, shelter=s, user_id=user_id)
        if target.role == "owner" and ShelterMember.objects.filter(shelter=s, role="owner").count() <= 1: return bad("last_owner", "A shelter needs at least one owner")
        target.delete(); audit(f"user:{request.user.id}", "shelter.member_remove", f"shelter:{s.slug}", user_id=int(user_id)); return Response(members_json(s))
