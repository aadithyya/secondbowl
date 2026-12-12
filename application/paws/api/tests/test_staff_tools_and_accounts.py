"""Tests for everything added in Phase 2. WRITTEN BUT NOT YET RUN: the first run may show mistakes in these tests as well as in the code."""
import re
import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from food.models import Suitability
from notifications.models import Notification
from notifications.services import notify
from orders.models import Order
from orders.services import fail_payment
from providers.models import ProviderMember
from shelters.models import ShelterMember
from .conftest import _admin, client_for
from .test_hardening import mk
U = get_user_model()
FULL = ["PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS", "DELIVERED"]
REASON = "The bag was torn and half of the food was missing"

@pytest.fixture(autouse=True)
def media(settings, tmp_path): settings.PUBLIC_MEDIA_ROOT = tmp_path / "pub"; settings.PRIVATE_MEDIA_ROOT = tmp_path / "priv"
@pytest.fixture
def crew2(world):
    pm, sm = U.objects.create_user("pm2", password="x"), U.objects.create_user("sm2", password="x")
    ProviderMember.objects.create(user=pm, provider=world["provider"]); ShelterMember.objects.create(user=sm, shelter=world["shelter"]); return dict(pm=pm, sm=sm)
def paid(world, key, qty=2):
    o = mk(world, key, qty); assert client_for(world["user"]).post(f"/api/v1/orders/{o.reference}/test-pay/").status_code == 200; return o.reference
def adv(user, ref, *steps):
    c = client_for(user)
    for s in steps: assert c.post(f"/api/v1/provider/orders/{ref}/advance/", {"to": s}, format="json").status_code == 200, s

# --- notifications
def test_order_events_notify_once(world, crew2):
    ref = paid(world, "n1"); client_for(world["user"]).post(f"/api/v1/orders/{ref}/test-pay/")          # a second callback must not notify again
    mine = client_for(world["user"]).get("/api/v1/notifications/").json(); assert [i["title"] for i in mine["items"]].count("Payment confirmed") == 1 and mine["unread"] == 1
    assert "New paid order" in [i["title"] for i in client_for(crew2["pm"]).get("/api/v1/notifications/").json()["items"]]
    client_for(world["user"]).post("/api/v1/notifications/read/", {"all": True}, format="json"); assert client_for(world["user"]).get("/api/v1/notifications/").json()["unread"] == 0
def test_notify_dedupes_by_key(world):
    notify(world["user"], "x", "T", dedupe_key="k1"); notify(world["user"], "x", "T", dedupe_key="k1"); assert Notification.objects.filter(user=world["user"]).count() == 1
def test_shelter_is_told_to_confirm_receipt(world, crew2):
    ref = paid(world, "n2"); adv(crew2["pm"], ref, *FULL); assert "Please confirm what arrived" in [i["title"] for i in client_for(crew2["sm"]).get("/api/v1/notifications/").json()["items"]]

# --- cancel and retry
def test_cancel_unpaid_releases_stock_but_not_paid_orders(world):
    o = mk(world, "c1"); c = client_for(world["user"]); world["ok"].refresh_from_db(); assert world["ok"].available_qty == 3
    assert c.post(f"/api/v1/orders/{o.reference}/cancel/").json()["status"] == "CANCELLED"; world["ok"].refresh_from_db(); assert world["ok"].available_qty == 5
    assert c.post(f"/api/v1/orders/{o.reference}/cancel/").status_code == 400
    ref = paid(world, "c2"); assert c.post(f"/api/v1/orders/{ref}/cancel/").json()["code"] == "not_cancellable"
    assert client_for(world["other"]).post(f"/api/v1/orders/{ref}/cancel/").status_code == 404
def test_retry_only_after_failed_payment(world):
    o = mk(world, "r1"); c = client_for(world["user"]); assert c.post(f"/api/v1/orders/{o.reference}/retry-payment/").json()["code"] == "not_retryable"
    fail_payment(o.id, "t"); assert c.post(f"/api/v1/orders/{o.reference}/retry-payment/").json()["status"] == "PENDING_PAYMENT"

# --- disputes and refunds
def test_dispute_then_refund_after_delivery(world, crew2):
    ref = paid(world, "d1"); c = client_for(world["user"]); assert c.post(f"/api/v1/orders/{ref}/dispute/", {"reason": REASON}, format="json").json()["code"] == "not_disputable"   # still only PAID
    adv(crew2["pm"], ref, *FULL); assert client_for(world["other"]).post(f"/api/v1/orders/{ref}/dispute/", {"reason": REASON}, format="json").status_code == 404
    assert c.post(f"/api/v1/orders/{ref}/dispute/", {"reason": "short"}, format="json").json()["code"] == "bad_reason"
    j = c.post(f"/api/v1/orders/{ref}/dispute/", {"reason": REASON}, format="json").json(); assert j["status"] == "DISPUTED" and j["dispute"]["status"] == "OPEN"
    assert c.post(f"/api/v1/orders/{ref}/dispute/", {"reason": REASON}, format="json").json()["code"] == "not_disputable"   # already under review
    adm, ops = client_for(world["staff"]), client_for(_admin("ops9", "operations")); did = adm.get("/api/v1/admin/disputes/").json()[0]["id"]
    assert ops.post(f"/api/v1/admin/disputes/{did}/resolve/", {"resolution": "REFUND", "notes": "x"}, format="json").status_code == 403
    assert adm.post(f"/api/v1/admin/disputes/{did}/resolve/", {"resolution": "REFUND", "notes": ""}, format="json").json()["code"] == "notes_required"
    assert adm.post(f"/api/v1/admin/disputes/{did}/resolve/", {"resolution": "REFUND", "notes": "Refund agreed"}, format="json").status_code == 200
    o = Order.objects.get(reference=ref); assert o.status == "REFUND_PENDING"; world["ok"].refresh_from_db(); assert world["ok"].available_qty == 3     # food was delivered: stock stays gone
    assert adm.post(f"/api/v1/admin/orders/{ref}/mark-refunded/", {"note": ""}, format="json").json()["code"] == "notes_required"
    assert adm.post(f"/api/v1/admin/orders/{ref}/mark-refunded/", {"note": "UPI ref 123"}, format="json").status_code == 200; assert Order.objects.get(reference=ref).status == "REFUNDED"
def test_refund_before_delivery_returns_stock_and_complete_resolution(world, crew2):
    ref = paid(world, "d2"); adv(crew2["pm"], ref, "PROVIDER_CONFIRMED"); client_for(world["user"]).post(f"/api/v1/orders/{ref}/dispute/", {"reason": REASON}, format="json")
    adm = client_for(world["staff"]); did = adm.get("/api/v1/admin/disputes/").json()[0]["id"]; adm.post(f"/api/v1/admin/disputes/{did}/resolve/", {"resolution": "REFUND", "notes": "Kitchen never cooked it"}, format="json")
    world["ok"].refresh_from_db(); assert world["ok"].available_qty == 5
    ref2 = paid(world, "d3"); adv(crew2["pm"], ref2, *FULL); client_for(world["user"]).post(f"/api/v1/orders/{ref2}/dispute/", {"reason": REASON}, format="json")
    did2 = adm.get("/api/v1/admin/disputes/").json()[0]["id"]; adm.post(f"/api/v1/admin/disputes/{did2}/resolve/", {"resolution": "COMPLETE", "notes": "Shelter confirmed it was fine"}, format="json"); assert Order.objects.get(reference=ref2).status == "COMPLETED"
def test_staff_can_open_a_dispute_for_a_receipt_problem(world, crew2):
    ref = paid(world, "d4"); adv(crew2["pm"], ref, *FULL); ops = client_for(_admin("ops8", "operations"))
    assert ops.post(f"/api/v1/admin/orders/{ref}/open-dispute/", {"reason": REASON}, format="json").status_code == 200 and Order.objects.get(reference=ref).status == "DISPUTED"
    assert client_for(world["user"]).post(f"/api/v1/admin/orders/{ref}/open-dispute/", {"reason": REASON}, format="json").status_code == 403
def test_start_refund_before_delivery_is_admin_only(world, crew2):
    ref = paid(world, "d5"); adv(crew2["pm"], ref, "PROVIDER_CONFIRMED")
    assert client_for(_admin("ops7", "operations")).post(f"/api/v1/admin/orders/{ref}/start-refund/", {"note": "x"}, format="json").status_code == 403
    assert client_for(world["staff"]).post(f"/api/v1/admin/orders/{ref}/start-refund/", {"note": "Kitchen closed"}, format="json").status_code == 200
    world["ok"].refresh_from_db(); assert world["ok"].available_qty == 5

# --- platform settings
def test_config_changes_price_new_orders_only(world):
    adm = client_for(world["staff"]); assert client_for(_admin("ops6", "operations")).put("/api/v1/admin/config/", {"tax_rate_percent": 5}, format="json").status_code == 403
    for bad in ({"tax_rate_percent": 50}, {"fulfillment_fees_paise": {"DIRECT_DELIVERY": -1}}, {"fulfillment_fees_paise": {"ROCKET": 5}}, {"unpaid_order_minutes": 1}, {}): assert adm.put("/api/v1/admin/config/", bad, format="json").status_code == 400, bad
    before = mk(world, "f0", 1); assert adm.put("/api/v1/admin/config/", {"fulfillment_fees_paise": {"DIRECT_DELIVERY": 5000}, "tax_rate_percent": 5}, format="json").status_code == 200
    after = mk(world, "f1", 2); before.refresh_from_db(); assert before.total_paise == 12000 + 4000 and after.total_paise == 24000 + 5000 + 1200
    assert APIClient().get("/api/v1/config/").json()["fulfillment_fees_paise"]["DIRECT_DELIVERY"] == 5000

# --- users and accounts
def test_user_admin_rules(world):
    adm, root, t = client_for(world["staff"]), client_for(U.objects.create_superuser("root", "r@x.com", "x")), world["other"]
    assert adm.post(f"/api/v1/admin/users/{t.id}/roles/", {"role": "operations", "action": "add"}, format="json").json()["roles"] == ["operations"]
    assert adm.post(f"/api/v1/admin/users/{t.id}/roles/", {"role": "admin", "action": "add"}, format="json").json()["code"] == "superuser_only"
    assert "admin" in root.post(f"/api/v1/admin/users/{t.id}/roles/", {"role": "admin", "action": "add"}, format="json").json()["roles"]
    assert adm.post(f"/api/v1/admin/users/{t.id}/links/", {"action": "add", "shelter_slug": "happy-tails"}, format="json").json()["shelters"] == ["happy-tails"]
    assert adm.post(f"/api/v1/admin/users/{world['staff'].id}/active/", {"active": False}, format="json").json()["code"] == "self"
    assert adm.post(f"/api/v1/admin/users/{t.id}/active/", {"active": False}, format="json").status_code == 200; t.refresh_from_db(); assert not t.is_active
    assert client_for(world["user"]).get("/api/v1/admin/users/").status_code == 403
def test_deletion_request_flow(world):
    c, adm = client_for(world["other"]), client_for(world["staff"])
    assert c.post("/api/v1/me/delete-request/", {"note": "bye"}, format="json").status_code == 201 and c.post("/api/v1/me/delete-request/", {}, format="json").status_code == 400
    rid = adm.get("/api/v1/admin/deletion-requests/").json()[0]["id"]; assert adm.post(f"/api/v1/admin/deletion-requests/{rid}/process/").status_code == 200
    u = world["other"]; u.refresh_from_db(); assert not u.is_active and u.username.startswith("deleted-") and u.email == "" and not u.has_usable_password()
def test_deletion_blocked_for_active_orders_and_staff(world):
    mk(world, "x1"); client_for(world["user"]).post("/api/v1/me/delete-request/", {}, format="json"); client_for(world["staff"]).post("/api/v1/me/delete-request/", {}, format="json")
    root = client_for(U.objects.create_superuser("root2", "r@x.com", "x")); codes = {r["username"]: r["id"] for r in root.get("/api/v1/admin/deletion-requests/").json()}
    assert root.post(f"/api/v1/admin/deletion-requests/{codes['a']}/process/").json()["code"] == "active_orders"; assert root.post(f"/api/v1/admin/deletion-requests/{codes['rev']}/process/").json()["code"] == "staff_account"
def test_export_and_email_preference(world):
    mk(world, "e1"); c = client_for(world["user"]); r = c.get("/api/v1/me/export/"); assert r.status_code == 200 and "attachment" in r["Content-Disposition"] and len(r.json()["orders"]) == 1
    assert APIClient().get("/api/v1/me/export/").status_code == 403
    assert c.patch("/api/v1/me/settings/", {"email_notifications": "no"}, format="json").status_code == 400; assert c.patch("/api/v1/me/settings/", {"email_notifications": False}, format="json").json() == {"email_notifications": False}
def test_email_edit_validated(world):
    c = client_for(world["user"]); assert c.patch("/api/v1/auth/me/", {"email": "nope"}, format="json").status_code == 400
    assert c.patch("/api/v1/auth/me/", {"email": "a@example.com"}, format="json").json()["email"] == "a@example.com"
def test_password_reset_off_without_email_and_works_with_it(world, settings, mailoutbox):
    c = APIClient(); assert c.post("/api/v1/auth/password-reset/", {"who": "a"}, format="json").json() == {"ok": True, "email_enabled": False} and len(mailoutbox) == 0
    world["user"].email = "a@example.com"; world["user"].save(); settings.NOTIFY_EMAIL = True
    assert c.post("/api/v1/auth/password-reset/", {"who": "a"}, format="json").json()["email_enabled"] is True and len(mailoutbox) == 1
    uid, tok = re.search(r"uid=([^&\s]+)&token=([^\s]+)", mailoutbox[0].body).groups()
    assert c.post("/api/v1/auth/password-reset/confirm/", {"uid": uid, "token": "bad", "new_password": "tr1cky-horse-9"}, format="json").json()["code"] == "bad_link"
    assert c.post("/api/v1/auth/password-reset/confirm/", {"uid": uid, "token": tok, "new_password": "123"}, format="json").json()["code"] == "weak_password"
    assert c.post("/api/v1/auth/password-reset/confirm/", {"uid": uid, "token": tok, "new_password": "tr1cky-horse-9"}, format="json").status_code == 200
    world["user"].refresh_from_db(); assert world["user"].check_password("tr1cky-horse-9")

# --- food safety, pause, photos, applications
def test_flagged_ingredients_need_a_written_reason(world):
    adm, lid = client_for(world["staff"]), world["pending"].id                      # Biryani: rice, spices, onion
    q = [x for x in adm.get("/api/v1/admin/food/").json() if x["id"] == lid][0]; assert "onion" in q["risk_flags"] and "preparation" in q["missing_info"]
    r = adm.post(f"/api/v1/admin/food/{lid}/review/", {"decision": "APPROVED", "guidance_reference": "Vet note"}, format="json"); assert r.status_code == 400 and "onion" in r.json()["message"]
    assert adm.post(f"/api/v1/admin/food/{lid}/review/", {"decision": "APPROVED", "guidance_reference": "Vet note", "notes": "Cooked onion removed before serving"}, format="json").status_code == 200
    assert adm.post(f"/api/v1/admin/food/{lid}/review/", {"decision": "REJECTED"}, format="json").status_code == 200       # rejecting never needs a reason
def test_pause_hides_and_blocks_ordering_and_safety_edits_void_approval(world, crew2):
    pc, lid = client_for(crew2["pm"]), world["ok"].id; url = f"/api/v1/provider/listings/{lid}/"; food = lambda: [f["id"] for f in APIClient().get("/api/v1/shelters/happy-tails/food/").json()]
    assert pc.patch(url, {"paused": True}, format="json").json()["paused"] is True and lid not in food()
    r = client_for(world["user"]).post("/api/v1/orders/", {"shelter": "happy-tails", "fulfillment_method": "DIRECT_DELIVERY", "items": [{"listing_id": lid, "quantity": 1}]}, format="json", headers={"Idempotency-Key": "p9"}); assert r.json()["code"] == "unavailable"
    pc.patch(url, {"paused": False}, format="json"); assert lid in food() and pc.patch(url, {"paused": "yes"}, format="json").status_code == 400
    assert pc.patch(url, {"shelf_life_hours": 0}, format="json").status_code == 400
    pc.patch(url, {"preparation": "Fried in oil"}, format="json"); world["ok"].refresh_from_db(); assert world["ok"].suitability_status == Suitability.PENDING_REVIEW and lid not in food()
def test_admin_removes_photos_only_as_admin(world):
    world["shelter"].cover_image = "a" * 32 + ".webp"; world["shelter"].save(); (world["shelter"].__class__.objects.filter(pk=world["shelter"].pk))
    assert client_for(world["user"]).post("/api/v1/admin/shelters/happy-tails/remove-photo/").status_code == 403
    assert client_for(world["staff"]).post("/api/v1/admin/shelters/happy-tails/remove-photo/").status_code == 200; world["shelter"].refresh_from_db(); assert world["shelter"].cover_image == ""
def test_rejected_shelter_can_resubmit_once(world, crew2):
    s = world["shelter"]; s.verification_status = "REJECTED"; s.save(); c = client_for(crew2["sm"])
    r = c.post("/api/v1/shelter-applications/happy-tails/resubmit/", {"private_address": "New road 5", "documents": [SimpleUploadedFile("d.pdf", b"%PDF-1.4 x")]}, format="multipart"); assert r.status_code == 200 and r.json()["verification_status"] == "PENDING"
    s.refresh_from_db(); assert s.private_address == "New road 5"; assert c.post("/api/v1/shelter-applications/happy-tails/resubmit/", {}, format="multipart").json()["code"] == "not_rejected"
    assert client_for(world["user"]).post("/api/v1/shelter-applications/happy-tails/resubmit/", {}, format="multipart").status_code == 404

# --- admin read endpoints
def test_overview_integrations_and_receipt_problem_filter(world):
    ops, adm = client_for(_admin("ops5", "operations")), client_for(world["staff"])
    assert {"shelters", "providers", "food", "disputes", "receipt_problems"} <= set(ops.get("/api/v1/admin/overview/").json()["queues"]); assert client_for(world["user"]).get("/api/v1/admin/overview/").status_code == 403
    assert adm.get("/api/v1/admin/integrations/").json()["planned"][0]["status"] == "not_connected"; assert ops.get("/api/v1/admin/integrations/").status_code == 403
    mk(world, "o1"); assert len(ops.get("/api/v1/admin/orders/").json()) == 1 and ops.get("/api/v1/admin/orders/?problem=1").json() == []
    assert ops.get("/api/v1/admin/orders/?q=nobody").json() == []; assert len(adm.get("/api/v1/admin/audit/?offset=0").json()) >= 0
