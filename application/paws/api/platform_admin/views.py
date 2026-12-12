from django.core import signing
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from assets.storage import StorageError
from core.models import audit
from core.roles import IsAdminRole, IsOpsOrAdmin
from food.models import FoodListing, review_listing
from notifications.services import notify_provider, notify_shelter
from onboarding import documents
from onboarding.views import bad, listing_json
from orders.models import Order
from orders.services import OrderError, PROVIDER_TARGETS
from orders.views import order_json
from providers.models import FoodProvider, ProviderVerification
from shelters.models import Shelter, ShelterDocument, ShelterVerification
DECISIONS = {"VERIFIED", "REJECTED"}
class ShelterDecision(APIView):
    permission_classes = [IsAdminRole]
    @transaction.atomic
    def post(self, request, slug):
        s, dec = get_object_or_404(Shelter, slug=slug), request.data.get("decision")
        if dec not in DECISIONS: return bad("bad_decision", "Decision must be VERIFIED or REJECTED")
        notes = (request.data.get("notes") or "")[:500]
        if dec == "REJECTED" and not notes: return bad("notes_required", "Say why the application was rejected")
        ShelterVerification.objects.create(shelter=s, decided_by=request.user, decision=dec, notes=notes)
        s.verification_status = dec; s.save(update_fields=["verification_status"])
        audit(f"admin:{request.user.id}", "shelter.decision", f"shelter:{s.slug}", decision=dec)
        notify_shelter(s.id, "shelter_verification", "Your shelter was verified" if dec == "VERIFIED" else "Your shelter application was not approved", notes or s.name, "/shelter/apply" if dec == "REJECTED" else "/shelter", f"shv:{s.id}:{ShelterVerification.objects.filter(shelter=s).count()}")
        return Response({"slug": s.slug, "verification_status": dec})
class DocumentServe(APIView):
    permission_classes = [IsAdminRole]          # token AND admin session are both required
    def get(self, request, token):
        try:
            d = ShelterDocument.objects.get(pk=documents.unsign(token)); data = documents.read_document(d.storage_name)
        except (signing.BadSignature, ShelterDocument.DoesNotExist, OSError, StorageError): raise Http404()
        r = HttpResponse(data, content_type=d.content_type); r["Content-Disposition"] = 'attachment; filename="document"'
        r["Cache-Control"] = "private, no-store"; r["X-Content-Type-Options"] = "nosniff"; return r
class ProviderDecision(APIView):
    permission_classes = [IsAdminRole]
    @transaction.atomic
    def post(self, request, pk):
        p, dec = get_object_or_404(FoodProvider, pk=pk), request.data.get("decision")
        if dec not in DECISIONS: return bad("bad_decision", "Decision must be VERIFIED or REJECTED")
        notes = (request.data.get("notes") or "")[:500]
        if dec == "REJECTED" and not notes: return bad("notes_required", "Say why the application was rejected")
        ProviderVerification.objects.create(provider=p, decided_by=request.user, decision=dec, notes=notes)
        p.verification_status = dec; p.save(update_fields=["verification_status"])
        audit(f"admin:{request.user.id}", "provider.decision", f"provider:{p.id}", decision=dec)
        notify_provider(p.id, "provider_verification", "Your kitchen was verified" if dec == "VERIFIED" else "Your kitchen application was not approved", notes or p.name, "/provider/apply" if dec == "REJECTED" else "/provider", f"prv:{p.id}:{ProviderVerification.objects.filter(provider=p).count()}")
        return Response({"id": p.id, "verification_status": dec})
class FoodReview(APIView):
    permission_classes = [IsAdminRole]
    def post(self, request, pk):
        d = request.data
        try: review_listing(get_object_or_404(FoodListing, pk=pk), request.user, d.get("decision"), d.get("notes", ""), d.get("guidance_reference", ""), d.get("checklist") if isinstance(d.get("checklist"), dict) else {})
        except ValueError as e: return bad("bad_review", str(e))
        return Response(listing_json(FoodListing.objects.get(pk=pk)))
class OpsOrders(APIView):
    permission_classes = [IsOpsOrAdmin]
    def get(self, request):
        qs = Order.objects.exclude(status__in=["DRAFT", "PENDING_PAYMENT", "PAYMENT_FAILED"]).select_related("shelter", "provider")
        return Response([order_json(o, provider_view=(o.fulfillment_method == "MANUAL")) for o in qs[:100]])
class OpsAdvance(APIView):
    """Ops may move MANUAL-fulfilment orders on a provider's behalf (e.g. phoned-in updates). Every move is audited."""
    permission_classes = [IsOpsOrAdmin]
    @transaction.atomic
    def post(self, request, ref):
        o, target = get_object_or_404(Order.objects.select_for_update(), reference=ref), request.data.get("to")
        if o.fulfillment_method != "MANUAL": return bad("not_manual", "Ops can only update manually fulfilled orders")
        if target not in PROVIDER_TARGETS or target == "PROVIDER_REJECTED": return bad("bad_target", "Not an allowed ops status")
        from orders.state_machine import InvalidTransition
        try: o.apply(target, f"ops:{request.user.id}", (request.data.get("note") or "")[:200])
        except InvalidTransition: return bad("bad_transition", f"Cannot go from {o.status} to {target}")
        audit(f"ops:{request.user.id}", "order.manual_advance", f"order:{o.reference}", to=target); return Response(order_json(o, provider_view=True))
