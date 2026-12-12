from rest_framework.test import APIClient
from django.core.management import call_command
from django.core.management.base import CommandError
import pytest
from .conftest import client_for
from .test_hardening import mk

def test_csrf_endpoint_sets_cookie(db):
    r = APIClient().get("/api/v1/auth/csrf/"); assert r.status_code == 200 and "csrftoken" in r.cookies

def test_public_config_has_fees_and_test_mode(db):
    j = APIClient().get("/api/v1/config/").json()
    assert j["fulfillment_fees_paise"]["DIRECT_DELIVERY"] == 4000 and j["payment_mode"] == "test"

def test_order_list_is_own_and_newest_first(world):
    a, b = mk(world, "l1", 1), mk(world, "l2", 1)
    assert [o["reference"] for o in client_for(world["user"]).get("/api/v1/orders/").json()] == [b.reference, a.reference]
    assert client_for(world["other"]).get("/api/v1/orders/").json() == []
    assert APIClient().get("/api/v1/orders/").status_code == 403

def test_seed_demo_is_idempotent_and_blocked_in_production(db, settings):
    settings.DEBUG = True; call_command("seed_demo"); call_command("seed_demo")
    assert len([s for s in APIClient().get("/api/v1/shelters/").json()]) == 2
    assert len(APIClient().get("/api/v1/shelters/demo-shelter-one/food/").json()) == 3
    settings.PRODUCTION = True
    with pytest.raises(CommandError): call_command("seed_demo")
