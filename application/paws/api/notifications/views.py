from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from core.pagination import paginate
from .models import Notification, NotificationPreference
from .email import email_enabled
from .services import CATEGORIES
def note_json(n): return {"id": n.id, "title": n.title, "body": n.body, "link": n.link, "category": n.category, "category_label": CATEGORIES.get(n.category, n.category), "read": bool(n.read_at), "at": n.created_at}
class NotificationList(APIView):
    def get(self, request):
        qs = Notification.objects.filter(user=request.user); unread = qs.filter(read_at__isnull=True).count(); q = request.query_params
        if q.get("filter") == "unread": qs = qs.filter(read_at__isnull=True)
        if q.get("category") in CATEGORIES: qs = qs.filter(category=q["category"])
        out = paginate(request, qs, note_json, 20); out["unread"] = unread; out["categories"] = CATEGORIES; return Response(out)
class MarkRead(APIView):
    def post(self, request):
        qs = Notification.objects.filter(user=request.user, read_at__isnull=True)
        if not request.data.get("all"): qs = qs.filter(id__in=[i for i in (request.data.get("ids") or []) if isinstance(i, int)])
        qs.update(read_at=timezone.now()); return Response({"ok": True})
class Preferences(APIView):
    def _out(self, user):
        have = {p.category: p for p in NotificationPreference.objects.filter(user=user)}
        return {"email_available": email_enabled(), "categories": [{"key": k, "label": v, "in_app": have[k].in_app if k in have else True, "email": have[k].email if k in have else True} for k, v in CATEGORIES.items()]}
    def get(self, request): return Response(self._out(request.user))
    def put(self, request):
        rows = request.data.get("preferences")
        if not isinstance(rows, list): return Response({"code": "bad_request", "message": "Send a list of preferences"}, status=400)
        for r in rows:
            if not isinstance(r, dict) or r.get("category") not in CATEGORIES or not isinstance(r.get("in_app"), bool) or not isinstance(r.get("email"), bool):
                return Response({"code": "bad_request", "message": "Each preference needs a known category and true or false for in_app and email"}, status=400)
        for r in rows: NotificationPreference.objects.update_or_create(user=request.user, category=r["category"], defaults={"in_app": r["in_app"], "email": r["email"]})
        return Response(self._out(request.user))
