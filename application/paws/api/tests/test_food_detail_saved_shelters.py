import pytest
from rest_framework.test import APIClient
from orders.models import Order
from .conftest import client_for
from .test_hardening import mk

def test_order_refs_use_new_prefix(world): assert mk(world, "r1").reference.startswith("SB-")

def test_food_detail_is_approved_only_and_has_category(world):
    world["ok"].category = "Cooked meals"; world["ok"].save()
    j = APIClient().get(f"/api/v1/shelters/happy-tails/food/{world['ok'].id}/").json()
    assert j["category"] == "Cooked meals" and j["suitability"] == "Approved for dogs"
    assert APIClient().get(f"/api/v1/shelters/happy-tails/food/{world['pending'].id}/").status_code == 404
    assert APIClient().get(f"/api/v1/shelters/unverified/food/{world['ok'].id}/").status_code == 404

def test_saved_shelters_are_private_and_idempotent(world):
    c = client_for(world["user"])
    assert c.put("/api/v1/me/saved-shelters/happy-tails/").status_code == 200 and c.put("/api/v1/me/saved-shelters/happy-tails/").status_code == 200
    assert [s["slug"] for s in c.get("/api/v1/me/saved-shelters/").json()] == ["happy-tails"]
    assert client_for(world["other"]).get("/api/v1/me/saved-shelters/").json() == []
    assert c.put("/api/v1/me/saved-shelters/unverified/").status_code == 404                 # unverified shelters cannot be saved
    assert APIClient().get("/api/v1/me/saved-shelters/").status_code == 403
    c.delete("/api/v1/me/saved-shelters/happy-tails/"); assert c.get("/api/v1/me/saved-shelters/").json() == []

def test_order_list_includes_shelter_slug(world):
    mk(world, "s1"); assert client_for(world["user"]).get("/api/v1/orders/").json()[0]["shelter_slug"] == "happy-tails"

def test_change_password(world):
    c = client_for(world["user"])
    assert c.post("/api/v1/auth/change-password/", {"old_password": "nope", "new_password": "tr1cky-horse-9"}, format="json").json()["code"] == "bad_credentials"
    assert c.post("/api/v1/auth/change-password/", {"old_password": "x", "new_password": "123"}, format="json").json()["code"] == "weak_password"
    assert c.post("/api/v1/auth/change-password/", {"old_password": "x", "new_password": "tr1cky-horse-9"}, format="json").status_code == 200
    world["user"].refresh_from_db(); assert world["user"].check_password("tr1cky-horse-9")
