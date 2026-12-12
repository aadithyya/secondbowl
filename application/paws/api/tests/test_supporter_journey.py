import pytest
from django.core.exceptions import PermissionDenied
from rest_framework.test import APIClient
from core.models import AppendOnlyError
from food.models import Suitability, review_listing, SuitabilityReview
from orders.models import Order, OrderEvent, Payment
from .conftest import client_for

def test_public_shelters_hide_private_fields_and_unverified(world):
    r = APIClient().get("/api/v1/shelters/"); assert r.status_code == 200
    assert [s["slug"] for s in r.json()] == ["happy-tails"]
    assert "SECRET" not in r.content.decode() and "9999999999" not in r.content.decode()
    assert APIClient().get("/api/v1/shelters/unverified/").status_code == 404

def test_food_list_shows_only_approved_in_stock(world):
    names = [f["name"] for f in APIClient().get("/api/v1/shelters/happy-tails/food/").json()]
    assert names == ["Plain rice and chicken"]

def test_order_totals_stock_and_event(world, body):
    r = client_for(world["user"]).post("/api/v1/orders/", body(), format="json", headers={"Idempotency-Key": "k1"})
    j = r.json(); assert r.status_code == 201 and j["status"] == "PENDING_PAYMENT"
    assert (j["subtotal_paise"], j["delivery_fee_paise"], j["total_paise"]) == (24000, 4000, 28000)
    world["ok"].refresh_from_db(); assert world["ok"].available_qty == 3
    assert [e["to"] for e in j["events"]] == ["PENDING_PAYMENT"]

def test_unapproved_food_blocked_and_stock_untouched(world, body):
    b = body(items=[{"listing_id": world["pending"].id, "quantity": 1}])
    r = client_for(world["user"]).post("/api/v1/orders/", b, format="json", headers={"Idempotency-Key": "k2"})
    assert r.status_code == 400 and r.json()["code"] == "not_approved"
    world["pending"].refresh_from_db(); assert world["pending"].available_qty == 5 and Order.objects.count() == 0

def test_cannot_oversell(world, body):
    r = client_for(world["user"]).post("/api/v1/orders/", body(items=[{"listing_id": world["ok"].id, "quantity": 6}]),
                                       format="json", headers={"Idempotency-Key": "k3"})
    assert r.status_code == 400 and r.json()["code"] == "insufficient_stock"

def test_same_idempotency_key_makes_one_order(world, body):
    c = client_for(world["user"])
    a = c.post("/api/v1/orders/", body(), format="json", headers={"Idempotency-Key": "dup"})
    b = c.post("/api/v1/orders/", body(), format="json", headers={"Idempotency-Key": "dup"})
    assert (a.status_code, b.status_code) == (201, 200) and a.json()["reference"] == b.json()["reference"]
    world["ok"].refresh_from_db(); assert world["ok"].available_qty == 3 and Order.objects.count() == 1

def test_missing_idempotency_key_rejected(world, body):
    assert client_for(world["user"]).post("/api/v1/orders/", body(), format="json").status_code == 400

def test_duplicate_payment_callback_pays_once(world, body):
    c = client_for(world["user"])
    ref = c.post("/api/v1/orders/", body(), format="json", headers={"Idempotency-Key": "p1"}).json()["reference"]
    for _ in range(2): r = c.post(f"/api/v1/orders/{ref}/test-pay/", headers={"X-Test-Payment-Ref": "cb_1"})
    assert r.json()["status"] == "PAID" and Payment.objects.count() == 1
    assert [e["to"] for e in r.json()["events"]] == ["PENDING_PAYMENT", "PAID"]
    assert r.json()["timeline"][0]["state"] == "current"

def test_test_gateway_disabled_in_production(world, body, settings):
    c = client_for(world["user"])
    ref = c.post("/api/v1/orders/", body(), format="json", headers={"Idempotency-Key": "p2"}).json()["reference"]
    settings.PAYMENT_GATEWAY = "razorpay"
    assert c.post(f"/api/v1/orders/{ref}/test-pay/").status_code == 404

def test_orders_private_to_owner(world, body):
    ref = client_for(world["user"]).post("/api/v1/orders/", body(), format="json", headers={"Idempotency-Key": "o1"}).json()["reference"]
    assert client_for(world["other"]).get(f"/api/v1/orders/{ref}/").status_code == 404
    assert APIClient().get(f"/api/v1/orders/{ref}/").status_code == 403

def test_only_staff_can_approve_food(world):
    with pytest.raises(PermissionDenied): review_listing(world["pending"], world["user"], Suitability.APPROVED)
    review_listing(world["pending"], world["staff"], Suitability.APPROVED, "checked", "ICAR dog feeding guide")
    world["pending"].refresh_from_db(); assert world["pending"].suitability_status == "APPROVED"
    assert SuitabilityReview.objects.count() == 1

def test_audit_rows_are_append_only(world, body):
    client_for(world["user"]).post("/api/v1/orders/", body(), format="json", headers={"Idempotency-Key": "a1"})
    e = OrderEvent.objects.first(); e.note = "tamper"
    with pytest.raises(AppendOnlyError): e.save()
    with pytest.raises(AppendOnlyError): e.delete()
