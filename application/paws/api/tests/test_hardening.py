import json, sqlite3
import pytest
from django.conf import settings as dj
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from core import backup
from core.models import AuditLog
from orders.models import Order, Payment
from orders.payments import sign_body
from orders.services import expire_unpaid_orders
from .conftest import client_for
U = get_user_model()
KEY = "whsec_test"
def mk(world, key="h1", qty=2):
    r = client_for(world["user"]).post("/api/v1/orders/", {"shelter": "happy-tails", "fulfillment_method": "DIRECT_DELIVERY",
        "items": [{"listing_id": world["ok"].id, "quantity": qty}]}, format="json", headers={"Idempotency-Key": key}); return Order.objects.get(reference=r.json()["reference"])
def hook(client, payload, secret=KEY, sig=None):
    raw = json.dumps(payload).encode()
    return client.post("/api/v1/payments/webhook/", raw, content_type="application/json", headers={"X-Signature": sig if sig is not None else sign_body(raw, secret)})

def test_login_is_throttled(db):
    c = APIClient(); codes = [c.post("/api/v1/auth/login/", {"username": "n", "password": "x"}, format="json").status_code for _ in range(12)]
    assert codes[:10] == [400] * 10 and codes[10] == 429

def test_all_private_endpoints_reject_anonymous(db):
    c = APIClient()
    for url in ["/api/v1/orders/SB-X/", "/api/v1/shelter/orders/", "/api/v1/provider/orders/", "/api/v1/ops/orders/", "/api/v1/admin/audit/",
                "/api/v1/admin/shelters/", "/api/v1/admin/food/", "/api/v1/me/impact/", "/api/v1/provider/listings/", "/api/v1/auth/me/"]:
        assert c.get(url).status_code == 403, url

def test_session_post_without_csrf_token_is_refused(world):
    c = APIClient(enforce_csrf_checks=True)
    assert c.post("/api/v1/auth/login/", {"username": "a", "password": "x"}, format="json").status_code == 200
    r = c.post("/api/v1/orders/", {"shelter": "happy-tails", "fulfillment_method": "MANUAL", "items": []}, format="json", headers={"Idempotency-Key": "c1"})
    assert r.status_code == 403

def test_webhook_off_without_secret(world, settings):
    settings.PAYMENT_WEBHOOK_SECRET = ""; assert hook(APIClient(), {}, secret="x").status_code == 404

@pytest.fixture
def armed(settings): settings.PAYMENT_WEBHOOK_SECRET = KEY

def test_webhook_rejects_bad_signature(world, armed):
    o = mk(world); r = hook(APIClient(), {"event": "payment.succeeded", "order_reference": o.reference, "gateway_ref": "g1", "amount_paise": o.total_paise}, sig="deadbeef")
    o.refresh_from_db(); assert r.status_code == 403 and o.status == "PENDING_PAYMENT" and AuditLog.objects.filter(action="webhook.bad_signature").exists()

def test_webhook_pays_once_even_if_replayed(world, armed):
    o = mk(world); ev = {"event": "payment.succeeded", "order_reference": o.reference, "gateway_ref": "g2", "amount_paise": o.total_paise}
    assert [hook(APIClient(), ev).status_code for _ in range(3)] == [200, 200, 200]
    o.refresh_from_db(); assert o.status == "PAID" and Payment.objects.filter(order=o).count() == 1 and o.events.filter(to_status="PAID").count() == 1

def test_webhook_amount_mismatch_refused_and_audited(world, armed):
    o = mk(world); r = hook(APIClient(), {"event": "payment.succeeded", "order_reference": o.reference, "gateway_ref": "g3", "amount_paise": 1})
    o.refresh_from_db(); assert r.json()["code"] == "amount_mismatch" and o.status == "PENDING_PAYMENT" and Payment.objects.count() == 0
    assert AuditLog.objects.filter(action="payment.amount_mismatch").exists()

def test_webhook_failure_event_is_idempotent_and_never_unpays(world, armed):
    o = mk(world); fail = {"event": "payment.failed", "order_reference": o.reference, "gateway_ref": "g4"}
    hook(APIClient(), fail); hook(APIClient(), fail); o.refresh_from_db(); assert o.status == "PAYMENT_FAILED" and o.events.filter(to_status="PAYMENT_FAILED").count() == 1
    paid = mk(world, "h9", 1); hook(APIClient(), {"event": "payment.succeeded", "order_reference": paid.reference, "gateway_ref": "g5", "amount_paise": paid.total_paise})
    hook(APIClient(), {"event": "payment.failed", "order_reference": paid.reference, "gateway_ref": "g6"}); paid.refresh_from_db(); assert paid.status == "PAID"

def test_unpaid_orders_expire_and_release_stock(world):
    stale, fresh, paid = mk(world, "e1", 1), mk(world, "e2", 1), mk(world, "e3", 1)
    client_for(world["user"]).post(f"/api/v1/orders/{paid.reference}/test-pay/")
    Order.objects.filter(pk__in=[stale.pk, paid.pk]).update(created_at=timezone.now() - timedelta(hours=2))
    world["ok"].refresh_from_db(); assert world["ok"].available_qty == 2
    assert expire_unpaid_orders() == 1 and expire_unpaid_orders() == 0                # second run does nothing
    for o in (stale, fresh, paid): o.refresh_from_db()
    assert (stale.status, fresh.status, paid.status) == ("CANCELLED", "PENDING_PAYMENT", "PAID")
    world["ok"].refresh_from_db(); assert world["ok"].available_qty == 3

def test_backup_restores_into_fresh_database(world, tmp_path):
    o = mk(world, "b1"); backup.backup_sqlite(tmp_path / "dump.sql")
    db = backup.restore_sqlite(tmp_path / "dump.sql", tmp_path / "restored.db")
    assert db.execute("select reference, total_paise from orders_order").fetchall() == [(o.reference, o.total_paise)]
    assert db.execute("select count(*) from shelters_shelter").fetchone()[0] == 2
    assert db.execute("select count(*) from orders_orderevent").fetchone()[0] == 1
