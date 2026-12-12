from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models, transaction
from core.models import AppendOnlyModel
from providers.models import FoodProvider
class Suitability(models.TextChoices):
    PENDING_REVIEW = "PENDING_REVIEW"; APPROVED = "APPROVED"; REJECTED = "REJECTED"; NEEDS_INFO = "NEEDS_INFO"   # "requires information"
    SUSPENDED = "SUSPENDED"; UNAVAILABLE = "UNAVAILABLE"; DEMO_ONLY = "DEMO_ONLY"
REVIEWER_DECISIONS = {Suitability.APPROVED, Suitability.REJECTED, Suitability.NEEDS_INFO, Suitability.SUSPENDED, Suitability.UNAVAILABLE}
CHECKLIST = ("ingredients", "preparation", "seasoning", "storage_expiry", "cross_contamination")
class FoodListing(models.Model):
    provider = models.ForeignKey(FoodProvider, on_delete=models.PROTECT, related_name="listings")
    name = models.CharField(max_length=120); price_paise = models.PositiveIntegerField()
    quantity_label = models.CharField(max_length=60); available_qty = models.PositiveIntegerField(default=0)
    ingredients = models.TextField(); storage_info = models.TextField(blank=True)
    animal_category = models.CharField(max_length=10, default="dog")
    preparation = models.TextField(blank=True)                 # how it was cooked
    seasoning = models.CharField(max_length=200, blank=True)   # salt, spices, oil, sauces ("None" is a valid answer)
    shelf_life_hours = models.PositiveIntegerField(null=True, blank=True)
    cross_contamination = models.CharField(max_length=300, blank=True)   # shared kitchen, allergens, other animals' food ("None" is a valid answer)
    paused = models.BooleanField(default=False)                # the kitchen can hide a listing without losing its approval or stock
    photo = models.CharField(max_length=64, blank=True)        # legacy file name from before the media system; no longer used
    category = models.CharField(max_length=40, blank=True)
    is_demo = models.BooleanField(default=False)               # sample data: never real, never veterinary approved, orderable only where ALLOW_DEMO_ORDERS is on
    suitability_status = models.CharField(max_length=24, choices=Suitability.choices, default=Suitability.PENDING_REVIEW)
class SuitabilityReview(AppendOnlyModel):
    listing = models.ForeignKey(FoodListing, on_delete=models.PROTECT, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=24, choices=Suitability.choices); notes = models.TextField(blank=True)
    guidance_reference = models.CharField(max_length=200, blank=True)   # veterinary / food-safety guidance relied on
    checklist = models.JSONField(default=dict)                          # what the reviewer confirmed they checked
    criteria_version = models.CharField(max_length=40, blank=True)
    provisional = models.BooleanField(default=False)                    # True while the review criteria have not been signed off by a qualified person
    created_at = models.DateTimeField(auto_now_add=True)
class FoodCriteriaSignoff(models.Model):
    """Immutable history of qualified food-safety criteria sign-offs.

    ``is_active`` is the single authoritative pointer. A superseded record is
    inactive but not revoked; an explicitly revoked record is inactive and has
    ``revoked_at`` set. The conditional unique constraint prevents two active
    sign-offs even when two administrators submit concurrently.
    """
    version = models.CharField(max_length=40); signed_by_name = models.CharField(max_length=120); qualification = models.CharField(max_length=200)
    reference = models.CharField(max_length=200)
    notes = models.CharField(max_length=500, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"); created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=False, db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True); revoked_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    revoked_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("is_active",), condition=models.Q(is_active=True), name="food_one_active_criteria_signoff")]

def criteria_status():
    """Return the one active sign-off. No fallback to superseded or revoked records."""
    s = FoodCriteriaSignoff.objects.filter(is_active=True, revoked_at__isnull=True).order_by("-id").first()
    return {"signed_off": bool(s), "id": s.id if s else None, "version": s.version if s else "", "signed_by_name": s.signed_by_name if s else "", "qualification": s.qualification if s else "", "reference": s.reference if s else "", "at": s.created_at if s else None}
def valid_approval(listing, status=None):
    """True only when the newest review is an approval, it was not provisional, and it was made under the criteria version that is signed off today."""
    status = status or criteria_status()
    r = listing.reviews.order_by("-id").first()
    return bool(status["signed_off"] and r and r.decision == Suitability.APPROVED and not r.provisional and r.criteria_version == status["version"])
def orderability(l, status=None):
    """The single server-side orderability rule for real and development demo food."""
    if l.provider.verification_status != "VERIFIED": return False, "The kitchen has not been verified."
    if l.animal_category != "dog": return False, "This food is not for dogs."
    if l.paused: return False, "The kitchen has paused this listing."
    if l.available_qty < 1: return False, "Out of stock."
    st = l.suitability_status
    # The model flag is authoritative: a demo record can never masquerade as
    # human-approved food, even if its status is corrupted or changed manually.
    if l.is_demo:
        if st != Suitability.DEMO_ONLY:
            return False, "Demo listings must remain in the demo-only state and cannot be approved as real food."
        return (True, "Demo food: sample data, never real food.") if settings.ALLOW_DEMO_ORDERS else (False, "Demo food can't be ordered here.")
    if st == Suitability.DEMO_ONLY:
        return False, "A demo-only status requires the listing's demo flag."
    if st == Suitability.PENDING_REVIEW: return False, "Waiting for a reviewer."
    if st == Suitability.NEEDS_INFO: return False, "The reviewer asked for more information."
    if st == Suitability.REJECTED: return False, "Not approved."
    if st == Suitability.SUSPENDED: return False, "Suspended by SecondBowl."
    if st == Suitability.UNAVAILABLE: return False, "Marked unavailable by a reviewer."
    if st == Suitability.APPROVED:
        status = status or criteria_status()
        if not status["signed_off"]: return False, "Approved only provisionally. Food can't be ordered until SecondBowl's food-safety criteria are signed off by a qualified person."
        if not valid_approval(l, status): return False, "The approval was given before the current criteria were signed off, or under an older version. It needs a new review."
        return True, ""
    return False, "Not available."
def eligible_listings():
    """Database version of orderability(): the only food supporters can see. Provisional approvals are never included."""
    from django.db.models import OuterRef, Q, Subquery
    status = criteria_status(); latest = SuitabilityReview.objects.filter(listing=OuterRef("pk")).order_by("-id")
    qs = FoodListing.objects.select_related("provider").filter(animal_category="dog", available_qty__gt=0, paused=False, provider__verification_status="VERIFIED")
    qs = qs.annotate(last_decision=Subquery(latest.values("decision")[:1]), last_provisional=Subquery(latest.values("provisional")[:1]), last_version=Subquery(latest.values("criteria_version")[:1]))
    cond = Q(pk__in=[])
    if status["signed_off"]:
        cond |= Q(is_demo=False, suitability_status=Suitability.APPROVED, last_decision=Suitability.APPROVED,
                  last_provisional=False, last_version=status["version"])
    if settings.ALLOW_DEMO_ORDERS:
        cond |= Q(is_demo=True, suitability_status=Suitability.DEMO_ONLY)
    return qs.filter(cond)
public_listings = eligible_listings          # older name, same rule
def serves(provider, shelter): return (not provider.service_areas) or shelter.district in provider.service_areas
TITLES = {"APPROVED": "Food approved", "REJECTED": "Food not approved", "NEEDS_INFO": "Food needs more information", "SUSPENDED": "Food suspended", "UNAVAILABLE": "Food marked unavailable"}
@transaction.atomic
def review_listing(listing, reviewer, decision, notes="", guidance_reference="", checklist=None):
    """A person decides, never the software. Approval needs every safety field, a cited guidance source, a completed checklist, and a written reason for any flagged ingredient."""
    from core.models import audit
    from core.roles import has_role
    from .safety import required_gaps, risk_flags
    if not has_role(reviewer, "admin"): raise PermissionDenied("Only admin reviewers can decide suitability")
    if decision not in REVIEWER_DECISIONS: raise ValueError("unknown decision")
    if listing.is_demo or listing.suitability_status == Suitability.DEMO_ONLY:
        raise ValueError("Demo food can never be approved or reviewed as real food")
    notes, checklist = (notes or "").strip(), checklist or {}
    if decision == Suitability.APPROVED:
        gaps = required_gaps(listing)
        if gaps: raise ValueError("Safety information is missing: " + ", ".join(gaps))
        if not (guidance_reference or "").strip(): raise ValueError("Approval requires a guidance reference")
        if not all(checklist.get(k) is True for k in CHECKLIST): raise ValueError("Confirm every item on the review checklist before approving")
        flags = risk_flags(listing.ingredients, listing.seasoning)
        if flags and not notes: raise ValueError("These need a written reason before approval: " + ", ".join(flags))
    elif not notes: raise ValueError("Say why, so the kitchen knows what to do")
    status = criteria_status()          # an ordinary approval is provisional until a qualified sign-off exists; it never makes food orderable by itself
    r = SuitabilityReview.objects.create(listing=listing, reviewer=reviewer, decision=decision, notes=notes, guidance_reference=guidance_reference or "", checklist={k: checklist.get(k) is True for k in CHECKLIST},
                                         criteria_version=status["version"] or "unsigned-draft", provisional=not status["signed_off"])
    listing.suitability_status = decision; listing.save(update_fields=["suitability_status"])
    audit(f"admin:{reviewer.id}", "food.review", f"listing:{listing.id}", decision=decision, provisional=r.provisional)
    from notifications.services import notify_provider
    notify_provider(listing.provider_id, "food_approval", TITLES[decision], f"{listing.name}" + (f": {notes}" if notes else ""), "/provider/listings", f"review:{r.id}")
    return r
