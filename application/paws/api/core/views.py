from django.db import connection
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
class Health(APIView):
    """For load balancers and container health checks. Answers 503 when the database is unreachable."""
    permission_classes, authentication_classes = [AllowAny], []
    def get(self, request):
        try: connection.ensure_connection(); connection.cursor().execute("select 1")
        except Exception: return Response({"status": "database_down"}, status=503)
        return Response({"status": "ok"})
