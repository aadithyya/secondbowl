from django.conf import settings
from django.core import signing
from django.http import FileResponse, Http404
from django.db.models import Sum
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from orders.models import Order
from orders.services import OrderError
from orders.views import order_json
from . import evidence, services
from .models import EvidenceFile, FeedingReport, ShelterReceipt, ShelterReceiptLine
def _fail(e): return Response({"code": e.code, "message": e.message}, status=404 if e.code == "not_found" else 400)
class ShelterOrders(APIView):
    def get(self, request):
        qs = Order.objects.filter(shelter__members__user=request.user).exclude(status__in=["DRAFT", "PENDING_PAYMENT", "PAYMENT_FAILED"])
        return Response([order_json(o) for o in qs.select_related("shelter", "provider")])
class ReceiptView(APIView):
    def post(self, request, ref):
        d = request.data
        try: o = services.confirm_receipt(request.user, ref, d.get("lines") or [], d.get("condition", "OK"), d.get("notes", ""))
        except OrderError as e: return _fail(e)
        return Response(order_json(o), status=201)
class FeedingReportView(APIView):
    throttle_classes, throttle_scope = [ScopedRateThrottle], "uploads"
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    def post(self, request, ref):
        try: o = services.submit_feeding_report(request.user, ref, request.data.get("notes"), request.FILES.getlist("photos"))
        except OrderError as e: return _fail(e)
        return Response(order_json(o), status=201)
class EvidenceServe(APIView):
    """The signed token is the capability; it is only ever put in responses for authorised viewers and expires quickly."""
    permission_classes = [AllowAny]; authentication_classes = []
    def get(self, request, token):
        try: f = EvidenceFile.objects.get(pk=evidence.unsign(token))
        except (signing.BadSignature, EvidenceFile.DoesNotExist): raise Http404()
        resp = FileResponse(open(settings.PRIVATE_MEDIA_ROOT / f.storage_name, "rb"), content_type=f.content_type)
        resp["Cache-Control"] = "private, no-store"; resp["X-Content-Type-Options"] = "nosniff"; return resp
class Impact(APIView):
    """Counts only what platform records support. Surplus-food redirected is not measured yet, so it is not shown."""
    def get(self, request):
        mine = Order.objects.filter(user=request.user)
        paid = mine.exclude(status__in=["DRAFT", "PENDING_PAYMENT", "PAYMENT_FAILED", "CANCELLED"])
        rc = ShelterReceipt.objects.filter(order__user=request.user)
        return Response({"orders_paid": paid.count(), "confirmed_receipts": rc.count(),
            "shelters_supported": rc.values("order__shelter").distinct().count(),
            "units_received": ShelterReceiptLine.objects.filter(receipt__order__user=request.user).aggregate(n=Sum("received_qty"))["n"] or 0,
            "feeding_reports": FeedingReport.objects.filter(order__user=request.user).count()})
