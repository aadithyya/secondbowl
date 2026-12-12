import uuid
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from assets import service as media
from assets.models import MediaAsset
from core.models import audit
from food.models import FoodListing, Suitability, criteria_status, orderability, valid_approval
from food.safety import required_gaps
from orders.services import OrderError
from providers.models import FoodProvider, ProviderMember
from receipts import evidence
from shelters.models import Shelter, ShelterDocument, ShelterMember
from . import documents
METHODS = {"SHELTER_PICKUP", "DIRECT_DELIVERY", "MANUAL"}
def bad(code, msg, status=400): return Response({"code": code, "message": msg}, status=status)
class ShelterApply(APIView):
    throttle_classes, throttle_scope = [ScopedRateThrottle], "uploads"
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    def post(self, request):
        d = request.data; req = ["name", "locality", "district", "private_address", "private_phone"]
        if any(not (d.get(k) or "").strip() for k in req): return bad("missing_fields", "Name, locality, district, address and phone are required")
        files = request.FILES.getlist("documents")
        if not files or len(files) > 3: return bad("documents_required", "Attach 1 to 3 supporting documents")
        try: clean = [documents.sanitize_document(f) for f in files]
        except OrderError as e: return bad(e.code, e.message)
        with transaction.atomic():
            dc = d.get("dog_count"); dc = int(dc) if str(dc or "").isdigit() else None
            s = Shelter.objects.create(slug=f"{slugify(d['name'])[:40]}-{uuid.uuid4().hex[:4]}", dog_count=dc,
                **{k: str(d.get(k) or "").strip() for k in ["name", "locality", "district", "description", "current_need", "receiving_hours", "private_address", "private_phone", "contact_email", "delivery_instructions"]})
            ShelterMember.objects.create(user=request.user, shelter=s)
            for data, ctype, ext in clean:
                name, digest = documents.store_document(data, ext); ShelterDocument.objects.create(shelter=s, storage_name=name, content_type=ctype, sha256=digest)
            audit(f"user:{request.user.id}", "shelter.apply", f"shelter:{s.slug}")
        return Response({"slug": s.slug, "verification_status": s.verification_status}, status=201)
class MyShelterApplications(APIView):
    def get(self, request):
        out = []
        for s in Shelter.objects.filter(members__user=request.user).prefetch_related("verifications"):
            last = s.verifications.order_by("-id").first()
            out.append({"slug": s.slug, "name": s.name, "verification_status": s.verification_status, "reviewer_notes": last.notes if last else ""})
        return Response(out)
class ProviderApply(APIView):
    def post(self, request):
        d = request.data; m = d.get("fulfillment_methods") or []
        if not (d.get("name") or "").strip() or not (d.get("fssai_license") or "").strip(): return bad("missing_fields", "Business name and FSSAI licence number are required")
        if not m or not set(m) <= METHODS: return bad("bad_methods", "Choose from SHELTER_PICKUP, DIRECT_DELIVERY, MANUAL")
        with transaction.atomic():
            areas = [str(a).strip()[:60] for a in (d.get("service_areas") or []) if str(a).strip()][:14]
            p = FoodProvider.objects.create(name=d["name"].strip(), fssai_license=d["fssai_license"].strip(), fulfillment_methods=m, service_areas=areas, contact_phone=str(d.get("contact_phone") or "").strip()[:30],
                                            contact_email=str(d.get("contact_email") or "").strip()[:120], address=str(d.get("address") or "").strip()[:300], business_details=str(d.get("business_details") or "").strip()[:1000])
            ProviderMember.objects.create(user=request.user, provider=p); audit(f"user:{request.user.id}", "provider.apply", f"provider:{p.id}")
        return Response({"id": p.id, "verification_status": p.verification_status}, status=201)
SAFETY_FIELDS = ("name", "ingredients", "storage_info", "quantity_label", "preparation", "seasoning", "shelf_life_hours", "cross_contamination")
RESETS_REVIEW = {Suitability.APPROVED, Suitability.NEEDS_INFO, Suitability.REJECTED, Suitability.UNAVAILABLE}
def listing_json(l):
    last = l.reviews.order_by("-id").first(); ok, why = orderability(l)
    return {"orderable": ok, "ordering_reason": why, "approval": {"provisional": bool(last and last.decision == Suitability.APPROVED and last.provisional), "valid": valid_approval(l)},
            "id": l.id, "name": l.name, "price_paise": l.price_paise, "quantity_label": l.quantity_label, "available_qty": l.available_qty, "category": l.category, "paused": l.paused, "demo": l.is_demo,
            "photos": media.owner_view(MediaAsset.Kind.FOOD_PHOTO, l), "preparation": l.preparation, "seasoning": l.seasoning, "shelf_life_hours": l.shelf_life_hours, "cross_contamination": l.cross_contamination,
            "ingredients": l.ingredients, "storage_info": l.storage_info, "suitability_status": l.suitability_status, "missing_info": required_gaps(l),
            "last_review": last and {"decision": last.decision, "notes": last.notes, "at": last.created_at}}
def my_provider(user, pid): return get_object_or_404(FoodProvider, pk=pid, members__user=user)
def _int(v, lo, hi): return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi
class Listings(APIView):
    def get(self, request): return Response([listing_json(l) for l in FoodListing.objects.filter(provider__members__user=request.user).order_by("-id")])
    def post(self, request):
        d = request.data; p = my_provider(request.user, d.get("provider_id"))
        if not _int(d.get("price_paise"), 1, 10_000_000): return bad("bad_price", "Give a price")
        sh = d.get("shelf_life_hours")
        if sh is not None and not _int(sh, 1, 720): return bad("bad_shelf_life", "Shelf life must be 1 to 720 hours")
        l = FoodListing(provider=p, name=str(d.get("name") or "").strip()[:120], ingredients=str(d.get("ingredients") or "").strip(), quantity_label=str(d.get("quantity_label") or "").strip()[:60],
                        storage_info=str(d.get("storage_info") or "").strip(), category=str(d.get("category") or "").strip()[:40], preparation=str(d.get("preparation") or "").strip()[:1000],
                        seasoning=str(d.get("seasoning") or "").strip()[:200], shelf_life_hours=sh, cross_contamination=str(d.get("cross_contamination") or "").strip()[:300],
                        price_paise=d["price_paise"], available_qty=max(int(d.get("available_qty") or 0), 0))
        gaps = required_gaps(l) + ([] if l.name else ["name"])
        if gaps: return bad("safety_info_required", "Every food listing needs: " + ", ".join(gaps) + ". Write \"None\" where it truly doesn't apply.")
        l.save(); audit(f"user:{request.user.id}", "listing.create", f"listing:{l.id}"); return Response(listing_json(l), status=201)
class ListingEdit(APIView):
    def patch(self, request, pk):
        l = get_object_or_404(FoodListing, pk=pk, provider__members__user=request.user); d = request.data; touched = [f for f in SAFETY_FIELDS if f in d]
        for f, lo in [("price_paise", 1), ("available_qty", 0)]:
            if f in d and not _int(d[f], lo, 10_000_000): return bad("bad_field", f"{f} must be a whole number of at least {lo}")
        if "paused" in d and not isinstance(d["paused"], bool): return bad("bad_field", "paused must be true or false")
        if "shelf_life_hours" in d and d["shelf_life_hours"] is not None and not _int(d["shelf_life_hours"], 1, 720): return bad("bad_shelf_life", "Shelf life must be 1 to 720 hours")
        changed = False
        for f in list(SAFETY_FIELDS) + ["price_paise", "available_qty", "category"]:
            if f in d:
                v = d[f].strip() if isinstance(d[f], str) else d[f]
                if v != getattr(l, f): setattr(l, f, v); changed = changed or f in SAFETY_FIELDS
        if "paused" in d: l.paused = d["paused"]
        gaps = required_gaps(l) if touched else []
        if gaps: return bad("safety_info_required", "These can't be empty: " + ", ".join(gaps) + ". Write \"None\" where it truly doesn't apply.")
        if changed and l.suitability_status in RESETS_REVIEW:
            l.suitability_status = Suitability.PENDING_REVIEW; audit(f"user:{request.user.id}", "listing.reset_review", f"listing:{l.id}")
        l.save(); return Response(listing_json(l))
class ListingResubmit(APIView):
    """Send food back for review after fixing what a reviewer asked for."""
    def post(self, request, pk):
        l = get_object_or_404(FoodListing, pk=pk, provider__members__user=request.user)
        if l.suitability_status not in (Suitability.NEEDS_INFO, Suitability.REJECTED, Suitability.UNAVAILABLE): return bad("not_resubmittable", "This listing is not waiting for changes")
        gaps = required_gaps(l)
        if gaps: return bad("safety_info_required", "Fill in: " + ", ".join(gaps))
        l.suitability_status = Suitability.PENDING_REVIEW; l.save(update_fields=["suitability_status"]); audit(f"user:{request.user.id}", "listing.resubmit", f"listing:{l.id}")
        from notifications.services import notify_staff
        notify_staff("food_approval", "Food waiting for review", l.name, "/admin/food", f"resubmit:{l.id}:{l.reviews.count()}"); return Response(listing_json(l))
class ListingPhoto(APIView):
    parser_classes = [MultiPartParser]; throttle_classes, throttle_scope = [ScopedRateThrottle], "uploads"
    def post(self, request, pk):
        l = get_object_or_404(FoodListing, pk=pk, provider__members__user=request.user); f = request.FILES.get("photo")
        if not f: return bad("photo_required", "Choose a photo")
        try: media.upload_public(MediaAsset.Kind.FOOD_PHOTO, f, request.user, l)
        except OrderError as e: return bad(e.code, e.message)
        return Response(listing_json(l))
    def delete(self, request, pk):
        l = get_object_or_404(FoodListing, pk=pk, provider__members__user=request.user); media.delete_slot(MediaAsset.Kind.FOOD_PHOTO, l, request.user); return Response(listing_json(l))
def provider_json(p, user=None):
    from providers.models import ProviderChangeRequest
    m = ProviderMember.objects.filter(provider=p, user=user).first() if user else None; pc = p.change_requests.filter(status="PENDING").first(); last = p.change_requests.exclude(status="PENDING").order_by("-id").first()
    return {"id": p.id, "name": p.name, "verification_status": p.verification_status, "fulfillment_methods": p.fulfillment_methods, "service_areas": p.service_areas, "fssai_license": p.fssai_license,
            "contact_phone": p.contact_phone, "contact_email": p.contact_email, "address": p.address, "business_details": p.business_details, "role": m.role if m else None,
            "photos": {"profile": media.owner_view(MediaAsset.Kind.PROVIDER_PROFILE, p)},
            "pending_change": pc and {"id": pc.id, "changes": pc.changes, "previous": pc.previous, "at": pc.created_at}, "last_decision": last and {"status": last.status, "notes": last.reviewer_notes, "at": last.decided_at}}
class MyProviders(APIView):
    def get(self, request): return Response([provider_json(p, request.user) for p in FoodProvider.objects.filter(members__user=request.user)])
PROV_DIRECT = {"contact_phone": 30, "contact_email": 120, "address": 300, "business_details": 1000}
PROV_SENSITIVE = {"name": 120, "fssai_license": 40}
class ProviderProfile(APIView):
    parser_classes = [JSONParser]
    def get(self, request, pk): return Response(provider_json(my_provider(request.user, pk), request.user))
    def patch(self, request, pk):
        from django.core.exceptions import ValidationError
        from django.core.validators import validate_email
        from providers.models import ProviderChangeRequest
        p, d = my_provider(request.user, pk), request.data; role = ProviderMember.objects.get(provider=p, user=request.user).role
        if "fulfillment_methods" in d:
            m = d["fulfillment_methods"]
            if not isinstance(m, list) or not m or not set(m) <= METHODS: return bad("bad_methods", "Choose at least one of SHELTER_PICKUP, DIRECT_DELIVERY, MANUAL")
            p.fulfillment_methods = m
        if "service_areas" in d:
            a = d["service_areas"]
            if not isinstance(a, list) or len(a) > 14 or any(not isinstance(x, str) or not x.strip() or len(x) > 60 for x in a): return bad("bad_areas", "Give up to 14 district names")
            p.service_areas = [x.strip() for x in a]
        for f, n in PROV_DIRECT.items():
            if f in d:
                v = d[f].strip() if isinstance(d[f], str) else None
                if v is None or len(v) > n: return bad("bad_field", f"{f} must be text up to {n} characters")
                if f == "contact_email" and v:
                    try: validate_email(v)
                    except ValidationError: return bad("bad_email", "That email address does not look right")
                setattr(p, f, v)
        sens = {}
        for f, n in PROV_SENSITIVE.items():
            if f in d:
                v = d[f].strip() if isinstance(d[f], str) else ""
                if not v or len(v) > n: return bad("bad_field", f"{f} can't be empty and must be up to {n} characters")
                if v != getattr(p, f): sens[f] = v
        note = ""
        if sens:
            if p.verification_status == "VERIFIED":
                if role != "owner": return bad("owner_only", "Only an owner can ask to change verified details", 403)
                cr = p.change_requests.filter(status="PENDING").first() or ProviderChangeRequest(provider=p, requested_by=request.user)
                cr.changes = {**cr.changes, **sens}; cr.previous = {k: getattr(p, k) for k in cr.changes}; cr.requested_by = request.user; cr.save()
                audit(f"user:{request.user.id}", "provider.change_requested", f"provider:{p.id}", fields=list(cr.changes))
                from notifications.services import notify_staff
                notify_staff("profile_changes", "Verified kitchen details to review", p.name, "/admin/change-requests", f"cr:provider:{cr.id}:{len(cr.changes)}"); note = "sent for review"
            else:
                for f, v in sens.items(): setattr(p, f, v)
        p.save(); audit(f"user:{request.user.id}", "provider.profile_update", f"provider:{p.id}")
        return Response({**provider_json(p, request.user), "note": note})
    def delete(self, request, pk):
        p = my_provider(request.user, pk); p.change_requests.filter(status="PENDING").delete(); return Response(provider_json(p, request.user))
class ProviderPhoto(APIView):
    parser_classes = [MultiPartParser]; throttle_classes, throttle_scope = [ScopedRateThrottle], "uploads"
    def post(self, request, pk):
        p, f = my_provider(request.user, pk), request.FILES.get("photo")
        if not f: return bad("photo_required", "Choose a photo")
        try: media.upload_public(MediaAsset.Kind.PROVIDER_PROFILE, f, request.user, p)
        except OrderError as e: return bad(e.code, e.message)
        return Response(provider_json(p, request.user))
    def delete(self, request, pk):
        p = my_provider(request.user, pk); media.delete_slot(MediaAsset.Kind.PROVIDER_PROFILE, p, request.user); return Response(provider_json(p, request.user))
class ShelterResubmit(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    def post(self, request, slug):
        s, d = get_object_or_404(Shelter, slug=slug, members__user=request.user), request.data
        if s.verification_status != "REJECTED": return bad("not_rejected", "Only a rejected application can be sent again")
        files = request.FILES.getlist("documents")
        if len(files) > 3: return bad("too_many_files", "At most 3 documents")
        try: clean = [documents.sanitize_document(f) for f in files]
        except OrderError as e: return bad(e.code, e.message)
        with transaction.atomic():
            for f in ["name", "locality", "district", "description", "current_need", "receiving_hours", "private_address", "private_phone"]:
                v = str(d.get(f) or "").strip()
                if v: setattr(s, f, v)
            s.verification_status = "PENDING"; s.save()
            for data, ctype, ext in clean:
                name, digest = documents.store_document(data, ext); ShelterDocument.objects.create(shelter=s, storage_name=name, content_type=ctype, sha256=digest)
            audit(f"user:{request.user.id}", "shelter.resubmit", f"shelter:{s.slug}")
        return Response({"slug": s.slug, "verification_status": s.verification_status})
class ProviderResubmit(APIView):
    def post(self, request, pk):
        p, d = get_object_or_404(FoodProvider, pk=pk, members__user=request.user), request.data
        if p.verification_status != "REJECTED": return bad("not_rejected", "Only a rejected application can be sent again")
        if d.get("fulfillment_methods") is not None:
            m = d["fulfillment_methods"]
            if not isinstance(m, list) or not m or not set(m) <= METHODS: return bad("bad_methods", "Choose from SHELTER_PICKUP, DIRECT_DELIVERY, MANUAL")
            p.fulfillment_methods = m
        for f, k in (("name", "name"), ("fssai_license", "fssai_license")):
            v = str(d.get(k) or "").strip()
            if v: setattr(p, f, v)
        p.verification_status = "PENDING"; p.save(); audit(f"user:{request.user.id}", "provider.resubmit", f"provider:{p.id}")
        return Response({"id": p.id, "verification_status": p.verification_status})
