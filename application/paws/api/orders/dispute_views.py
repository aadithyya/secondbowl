from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from core.pagination import paginate
from . import disputes as svc
from .models import Dispute
from .services import OrderError
def fail(e): return Response({"code": e.code, "message": e.message}, status=404 if e.code == "not_found" else (403 if e.code == "forbidden" else 400))
def visible(user):
    from providers.models import ProviderMember
    from shelters.models import ShelterMember
    from django.db.models import Q
    q = Q(order__user=user) | Q(order__shelter__members__user=user) | Q(order__provider__members__user=user)
    return Dispute.objects.filter(q).select_related("order", "order__shelter", "order__provider", "order__user", "assigned_to").distinct().order_by("-updated_at")
class OrderDisputes(APIView):
    """GET: what this person can report for the order. POST: open a report (optionally with up to 3 photos)."""
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    def get(self, request, ref):
        try: return Response(svc.options(request.user, ref))
        except OrderError as e: return fail(e)
    def post(self, request, ref):
        try: d = svc.open_dispute(request.user, ref, request.data.get("category") or "OTHER", request.data.get("description") or request.data.get("reason"), request.FILES.getlist("photos"))
        except OrderError as e: return fail(e)
        o, role = svc.party_for(request.user, ref); return Response(svc.dispute_json(d, request.user, role, True), status=201)
class MyDisputes(APIView):
    def get(self, request):
        qs = visible(request.user); st = request.query_params.get("status")
        if st == "open": qs = qs.exclude(status="RESOLVED")
        elif st == "closed": qs = qs.filter(status="RESOLVED")
        def one(d):
            o, role = svc.party_for(request.user, d.order.reference); return svc.dispute_json(d, request.user, role)
        return Response(paginate(request, qs, one, 20))
class DisputeDetail(APIView):
    def get(self, request, pk):
        d = Dispute.objects.select_related("order", "order__shelter", "order__provider", "order__user", "assigned_to").filter(pk=pk).first()
        o, role = svc.party_for(request.user, d.order.reference) if d else (None, None)
        if not o: return Response({"code": "not_found", "message": "Report not found"}, status=404)
        return Response(svc.dispute_json(d, request.user, role, True))
class DisputeMessages(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    def post(self, request, pk):
        try: svc.post_message(request.user, pk, request.data.get("body"), request.FILES.getlist("photos"))
        except OrderError as e: return fail(e)
        d = Dispute.objects.select_related("order", "order__shelter", "order__provider", "order__user", "assigned_to").get(pk=pk); o, role = svc.party_for(request.user, d.order.reference)
        return Response(svc.dispute_json(d, request.user, role, True), status=201)
