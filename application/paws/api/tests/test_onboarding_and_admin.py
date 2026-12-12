import io
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from core.models import AppendOnlyError, AuditLog
from food.models import FoodListing
from orders.models import Order
from providers.models import FoodProvider, ProviderMember
from shelters.models import Shelter
from .conftest import client_for, _admin
from .test_fulfilment_and_evidence import photo, place, advance, FULL, lines
U = get_user_model()
@pytest.fixture(autouse=True)
def private_dir(settings, tmp_path): settings.PRIVATE_MEDIA_ROOT = tmp_path / "private"
PDF = lambda: SimpleUploadedFile("reg.pdf", b"%PDF-1.4 fake but pdf-shaped", content_type="application/pdf")
APPLY = {"name": "Paws Haven", "locality": "Karunagappally", "district": "Kollam", "private_address": "HIDDEN LANE 9", "private_phone": "8888888888", "dog_count": "30"}

def test_register_login_me_and_password_rules(db):
    c = APIClient()
    assert c.post("/api/v1/auth/register/", {"username": "z", "password": "123"}, format="json").json()["code"] == "weak_password"
    r = c.post("/api/v1/auth/register/", {"username": "zed", "password": "tr1cky-horse-9"}, format="json"); assert r.status_code == 201 and r.json()["roles"] == []
    assert c.post("/api/v1/auth/register/", {"username": "ZED", "password": "tr1cky-horse-9"}, format="json").json()["code"] == "username_taken"
    c2 = APIClient(); assert c2.post("/api/v1/auth/login/", {"username": "zed", "password": "nope"}, format="json").status_code == 400
    assert c2.post("/api/v1/auth/login/", {"username": "zed", "password": "tr1cky-horse-9"}, format="json").status_code == 200 and c2.get("/api/v1/auth/me/").json()["username"] == "zed"
    assert not U.objects.get(username="zed").is_staff

def test_shelter_not_public_until_admin_verifies(world):
    sup = client_for(world["user"])
    assert sup.post("/api/v1/shelter-applications/", APPLY, format="multipart").json()["code"] == "documents_required"
    r = sup.post("/api/v1/shelter-applications/", {**APPLY, "documents": [PDF(), photo()]}, format="multipart"); slug = r.json()["slug"]
    assert r.status_code == 201 and r.json()["verification_status"] == "PENDING"
    assert slug not in [s["slug"] for s in APIClient().get("/api/v1/shelters/").json()]
    assert sup.post(f"/api/v1/admin/shelters/{slug}/decision/", {"decision": "VERIFIED"}, format="json").status_code == 403    # cannot self-verify
    ops = client_for(_admin("ops1", "operations")); assert ops.post(f"/api/v1/admin/shelters/{slug}/decision/", {"decision": "VERIFIED"}, format="json").status_code == 403
    adm = client_for(world["staff"])
    assert adm.post(f"/api/v1/admin/shelters/{slug}/decision/", {"decision": "REJECTED"}, format="json").json()["code"] == "notes_required"
    adm.post(f"/api/v1/admin/shelters/{slug}/decision/", {"decision": "REJECTED", "notes": "Licence unreadable"}, format="json")
    assert sup.get("/api/v1/shelter-applications/mine/").json()[0]["reviewer_notes"] == "Licence unreadable"
    assert adm.post(f"/api/v1/admin/shelters/{slug}/decision/", {"decision": "VERIFIED"}, format="json").status_code == 200
    assert slug in [s["slug"] for s in APIClient().get("/api/v1/shelters/").json()]
    assert "HIDDEN LANE" not in APIClient().get("/api/v1/shelters/").content.decode()
    assert AuditLog.objects.filter(action="shelter.decision").count() == 2

def test_documents_validated_and_admin_only(world):
    sup = client_for(world["user"])
    bad = sup.post("/api/v1/shelter-applications/", {**APPLY, "documents": [SimpleUploadedFile("x.pdf", b"not a pdf")]}, format="multipart")
    assert bad.json()["code"] == "bad_file_type" and Shelter.objects.count() == 2        # nothing created by the rejected application
    slug = sup.post("/api/v1/shelter-applications/", {**APPLY, "documents": [PDF()]}, format="multipart").json()["slug"]
    url = next(s for s in client_for(world["staff"]).get("/api/v1/admin/shelters/").json() if s["slug"] == slug)["documents"][0]["url"]
    ok = client_for(world["staff"]).get(url); assert ok.status_code == 200 and "attachment" in ok["Content-Disposition"]
    assert sup.get(url).status_code == 403 and APIClient().get(url).status_code == 403

def test_provider_application_and_decision(world):
    sup = client_for(world["user"])
    assert sup.post("/api/v1/provider-applications/", {"name": "Cafe", "fssai_license": "", "fulfillment_methods": ["MANUAL"]}, format="json").status_code == 400
    pid = sup.post("/api/v1/provider-applications/", {"name": "Cafe", "fssai_license": "123456", "fulfillment_methods": ["MANUAL"]}, format="json").json()["id"]
    assert sup.post(f"/api/v1/admin/providers/{pid}/decision/", {"decision": "VERIFIED"}, format="json").status_code == 403
    client_for(world["staff"]).post(f"/api/v1/admin/providers/{pid}/decision/", {"decision": "VERIFIED"}, format="json")
    assert FoodProvider.objects.get(pk=pid).verification_status == "VERIFIED"

def test_listing_lifecycle_and_review_gate(world):
    pm = U.objects.create_user("prov", password="x"); ProviderMember.objects.create(user=pm, provider=world["provider"]); pc = client_for(pm)
    body = {"provider_id": world["provider"].id, "name": "Boiled egg rice", "ingredients": "rice, egg", "quantity_label": "500 g", "price_paise": 9000, "available_qty": 4}
    r = pc.post("/api/v1/provider/listings/", body, format="json"); lid = r.json()["id"]
    assert r.status_code == 201 and r.json()["suitability_status"] == "PENDING_REVIEW"
    assert pc.post("/api/v1/provider/listings/", {**body, "provider_id": 9999}, format="json").status_code == 404
    food = lambda: [f["id"] for f in APIClient().get("/api/v1/shelters/happy-tails/food/").json()]
    assert lid not in food()
    assert client_for(world["user"]).post(f"/api/v1/admin/food/{lid}/review/", {"decision": "APPROVED", "guidance_reference": "x"}, format="json").status_code == 403
    ops = client_for(_admin("ops2", "operations"))
    assert lid in [f["id"] for f in ops.get("/api/v1/admin/food/").json()] and ops.post(f"/api/v1/admin/food/{lid}/review/", {"decision": "APPROVED", "guidance_reference": "x"}, format="json").status_code == 403
    adm = client_for(world["staff"])
    assert adm.post(f"/api/v1/admin/food/{lid}/review/", {"decision": "APPROVED"}, format="json").json()["code"] == "bad_review"        # must cite guidance
    assert adm.post(f"/api/v1/admin/food/{lid}/review/", {"decision": "APPROVED", "guidance_reference": "Vet Dr A, 2026-11-10"}, format="json").status_code == 200
    assert lid in food()
    pc.patch(f"/api/v1/provider/listings/{lid}/", {"price_paise": 9500, "available_qty": 3}, format="json")      # price/stock: no re-review
    assert lid in food()
    pc.patch(f"/api/v1/provider/listings/{lid}/", {"ingredients": "rice, egg, onion"}, format="json")           # ingredients changed: approval voided
    assert lid not in food() and FoodListing.objects.get(pk=lid).suitability_status == "PENDING_REVIEW"

def test_ops_can_advance_only_manual_orders_and_is_audited(world):
    world["provider"].fulfillment_methods = ["DIRECT_DELIVERY", "SHELTER_PICKUP", "MANUAL"]; world["provider"].save()
    c = client_for(world["user"]); mk = lambda m, k: (c.post("/api/v1/orders/", {"shelter": "happy-tails", "fulfillment_method": m, "items": [{"listing_id": world["ok"].id, "quantity": 1}]},
        format="json", headers={"Idempotency-Key": k}).json()["reference"])
    man, auto = mk("MANUAL", "m1"), mk("DIRECT_DELIVERY", "m2")
    for r in (man, auto): c.post(f"/api/v1/orders/{r}/test-pay/")
    ops = client_for(_admin("ops3", "operations"))
    assert ops.post(f"/api/v1/ops/orders/{auto}/advance/", {"to": "PROVIDER_CONFIRMED"}, format="json").json()["code"] == "not_manual"
    assert ops.post(f"/api/v1/ops/orders/{man}/advance/", {"to": "DELIVERED"}, format="json").json()["code"] == "bad_transition"
    assert ops.post(f"/api/v1/ops/orders/{man}/advance/", {"to": "PROVIDER_CONFIRMED", "note": "phoned kitchen"}, format="json").json()["status"] == "PROVIDER_CONFIRMED"
    assert AuditLog.objects.filter(action="order.manual_advance", target=f"order:{man}").exists()
    assert client_for(world["user"]).post(f"/api/v1/ops/orders/{man}/advance/", {"to": "PREPARING"}, format="json").status_code == 403

def test_audit_view_admin_only_and_append_only(world):
    client_for(world["staff"]).post("/api/v1/admin/providers/%d/decision/" % world["provider"].id, {"decision": "VERIFIED"}, format="json")
    assert client_for(world["staff"]).get("/api/v1/admin/audit/").json()[0]["action"] == "provider.decision"
    assert client_for(_admin("ops4", "operations")).get("/api/v1/admin/audit/").status_code == 403
    a = AuditLog.objects.first(); a.actor = "x"
    with pytest.raises(AppendOnlyError): a.save()
    with pytest.raises(AppendOnlyError): a.delete()
