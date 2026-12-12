from django.contrib.auth import authenticate, update_session_auth_hash, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
U = get_user_model()
def me_json(u):
    from providers.models import ProviderMember
    from shelters.models import ShelterMember
    return {"id": u.id, "username": u.username, "shelters": list(ShelterMember.objects.filter(user=u).values_list("shelter__slug", flat=True)),
            "providers": list(ProviderMember.objects.filter(user=u).values_list("provider_id", flat=True)), "roles": sorted(set(u.groups.values_list("name", flat=True)) | ({"admin"} if u.is_superuser else set()))}
class Register(APIView):
    throttle_classes, throttle_scope = [ScopedRateThrottle], "auth"
    permission_classes, authentication_classes = [AllowAny], []
    def post(self, request):
        d = request.data; name, pw = (d.get("username") or "").strip(), d.get("password") or ""
        if not name or U.objects.filter(username__iexact=name).exists(): return Response({"code": "username_taken", "message": "Choose another username"}, status=400)
        try: validate_password(pw)
        except ValidationError as e: return Response({"code": "weak_password", "message": " ".join(e.messages)}, status=400)
        u = U.objects.create_user(name, email=d.get("email", ""), password=pw)       # always a plain supporter, never staff
        login(request, u); return Response(me_json(u), status=201)
class Login(APIView):
    throttle_classes, throttle_scope = [ScopedRateThrottle], "auth"
    permission_classes, authentication_classes = [AllowAny], []
    def post(self, request):
        u = authenticate(request, username=request.data.get("username"), password=request.data.get("password"))
        if not u: return Response({"code": "bad_credentials", "message": "Wrong username or password"}, status=400)
        login(request, u); return Response(me_json(u))
class Logout(APIView):
    def post(self, request): logout(request); return Response(status=204)
class Me(APIView):
    def get(self, request): return Response({**me_json(request.user), "email": request.user.email})
    def patch(self, request):
        from django.core.validators import validate_email
        email = (request.data.get("email") or "").strip()
        if email:
            try: validate_email(email)
            except ValidationError: return Response({"code": "bad_email", "message": "That email address does not look right"}, status=400)
        request.user.email = email; request.user.save(update_fields=["email"]); return Response({**me_json(request.user), "email": email})

@method_decorator(ensure_csrf_cookie, name="dispatch")
class Csrf(APIView):
    """Call once on page load so the browser holds a CSRF cookie to echo back in X-CSRFToken."""
    permission_classes, authentication_classes = [AllowAny], []
    def get(self, request): return Response({"ok": True})

class ChangePassword(APIView):
    def post(self, request):
        d = request.data
        if not request.user.check_password(d.get("old_password") or ""): return Response({"code": "bad_credentials", "message": "Your current password is wrong"}, status=400)
        try: validate_password(d.get("new_password") or "", request.user)
        except ValidationError as e: return Response({"code": "weak_password", "message": " ".join(e.messages)}, status=400)
        request.user.set_password(d["new_password"]); request.user.save(); update_session_auth_hash(request, request.user); return Response({"ok": True})

class ResetRequest(APIView):
    """Sends a reset link only when email is enabled. The answer is always the same so it never reveals who has an account."""
    permission_classes, authentication_classes = [AllowAny], []
    throttle_classes, throttle_scope = [ScopedRateThrottle], "auth"
    def post(self, request):
        from django.conf import settings
        from django.contrib.auth.tokens import default_token_generator
        from django.db.models import Q
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        from notifications.email import email_enabled, send_email
        who = (request.data.get("who") or "").strip()
        if who and email_enabled():
            for u in U.objects.filter(Q(username__iexact=who) | Q(email__iexact=who), is_active=True).exclude(email="")[:3]:
                link = f"{settings.SITE_URL}/reset-password?uid={urlsafe_base64_encode(force_bytes(u.pk))}&token={default_token_generator.make_token(u)}"
                try: send_email(u.email, "SecondBowl: reset your password", f"Use this link to choose a new password:\n{link}\n\nIf you did not ask for this, ignore this email.")
                except Exception as e:
                    from core.errors import report
                    report(e, where="password_reset")
        from notifications.email import email_enabled as on
        return Response({"ok": True, "email_enabled": on()})
class ResetConfirm(APIView):
    permission_classes, authentication_classes = [AllowAny], []
    throttle_classes, throttle_scope = [ScopedRateThrottle], "auth"
    def post(self, request):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_decode
        try: u = U.objects.get(pk=urlsafe_base64_decode(request.data.get("uid") or "").decode(), is_active=True)
        except Exception: u = None
        if not u or not default_token_generator.check_token(u, request.data.get("token") or ""): return Response({"code": "bad_link", "message": "This reset link is not valid any more. Ask for a new one."}, status=400)
        try: validate_password(request.data.get("new_password") or "", u)
        except ValidationError as e: return Response({"code": "weak_password", "message": " ".join(e.messages)}, status=400)
        u.set_password(request.data["new_password"]); u.save(); return Response({"ok": True})

class MySettings(APIView):
    def get(self, request):
        from .models import UserSettings
        s, _ = UserSettings.objects.get_or_create(user=request.user); return Response({"email_notifications": s.email_notifications})
    def patch(self, request):
        from .models import UserSettings
        v = request.data.get("email_notifications")
        if not isinstance(v, bool): return Response({"code": "bad_request", "message": "email_notifications must be true or false"}, status=400)
        s, _ = UserSettings.objects.get_or_create(user=request.user); s.email_notifications = v; s.save(); return Response({"email_notifications": v})
class Export(APIView):
    """Everything the app holds about the signed-in person, as a JSON download."""
    def get(self, request):
        from notifications.models import Notification
        from orders.models import Dispute, Order
        from shelters.models import SavedShelter
        u = request.user
        data = {"account": {"username": u.username, "email": u.email, "joined": u.date_joined},
            "orders": [{"reference": o.reference, "status": o.status, "shelter": o.shelter.name, "kitchen": o.provider.name, "method": o.fulfillment_method, "food_paise": o.subtotal_paise,
                        "delivery_paise": o.delivery_fee_paise, "tax_paise": o.tax_paise, "total_paise": o.total_paise, "placed_at": o.created_at,
                        "items": [{"name": i.listing.name, "quantity": i.quantity, "unit_price_paise": i.unit_price_paise} for i in o.items.all()],
                        "steps": [{"status": e.to_status, "at": e.created_at} for e in o.events.all()]} for o in Order.objects.filter(user=u).select_related("shelter", "provider")],
            "saved_shelters": list(SavedShelter.objects.filter(user=u).values_list("shelter__slug", flat=True)),
            "problems_reported": [{"order": d.order.reference, "reason": d.reason, "status": d.status, "resolution": d.resolution} for d in Dispute.objects.filter(opened_by=u).select_related("order")],
            "notifications": [{"title": n.title, "body": n.body, "at": n.created_at} for n in Notification.objects.filter(user=u)]}
        resp = Response(data); resp["Content-Disposition"] = 'attachment; filename="secondbowl-my-data.json"'; return resp
class DeleteRequest(APIView):
    def get(self, request):
        from .models import DeletionRequest
        return Response({"pending": DeletionRequest.objects.filter(user=request.user, status="PENDING").exists()})
    def post(self, request):
        from core.models import audit
        from .models import DeletionRequest
        if DeletionRequest.objects.filter(user=request.user, status="PENDING").exists(): return Response({"code": "already_requested", "message": "You have already asked. A SecondBowl admin will process it."}, status=400)
        DeletionRequest.objects.create(user=request.user, note=(request.data.get("note") or "")[:300]); audit(f"user:{request.user.id}", "account.deletion_requested", f"user:{request.user.id}")
        return Response({"pending": True}, status=201)
