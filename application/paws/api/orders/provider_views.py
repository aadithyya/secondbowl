from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Order
from .services import OrderError, provider_advance
from .views import order_json
class ProviderOrders(APIView):
    def get(self, request):
        qs = Order.objects.filter(provider__members__user=request.user).exclude(status__in=["DRAFT", "PENDING_PAYMENT", "PAYMENT_FAILED"])
        return Response([order_json(o, provider_view=True) for o in qs.select_related("shelter", "provider")])
class ProviderAdvance(APIView):
    def post(self, request, ref):
        try: o = provider_advance(request.user, ref, request.data.get("to"))
        except OrderError as e: return Response({"code": e.code, "message": e.message}, status=404 if e.code == "not_found" else 400)
        return Response(order_json(o, provider_view=True))
