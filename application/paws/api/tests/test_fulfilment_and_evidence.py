import io, time
import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient
from orders.models import Order
from providers.models import FoodProvider, ProviderMember
from shelters.models import ShelterMember
from receipts import evidence
from receipts.models import EvidenceFile, ShelterReceipt
from .conftest import client_for
U = get_user_model()

@pytest.fixture(autouse=True)
def private_dir(settings, tmp_path): settings.PRIVATE_MEDIA_ROOT = tmp_path / "private"

@pytest.fixture
def crew(world):
    sm, pm, po = U.objects.create_user("sm", password="x"), U.objects.create_user("pm", password="x"), U.objects.create_user("po", password="x")
    ShelterMember.objects.create(user=sm, shelter=world["shelter"]); ProviderMember.objects.create(user=pm, provider=world["provider"])
    other = FoodProvider.objects.create(name="Other", verification_status="VERIFIED", fulfillment_methods=["MANUAL"])
    ProviderMember.objects.create(user=po, provider=other)
    return dict(sm=sm, pm=pm, po=po)

def photo(fmt="JPEG", exif=False, size=(40, 30)):
    im, buf = Image.new("RGB", size, (200, 100, 50)), io.BytesIO()
    if exif:
        e = Image.Exif(); e[0x010F] = "SecretCam"; e[0x8825] = {1: "N"}; im.save(buf, fmt, exif=e.tobytes())
    else: im.save(buf, fmt)
    return SimpleUploadedFile("p." + fmt.lower(), buf.getvalue(), content_type="image/jpeg")

def place(world, key="f1"):
    c = client_for(world["user"])
    ref = c.post("/api/v1/orders/", {"shelter": "happy-tails", "fulfillment_method": "DIRECT_DELIVERY",
        "items": [{"listing_id": world["ok"].id, "quantity": 2}]}, format="json", headers={"Idempotency-Key": key}).json()["reference"]
    c.post(f"/api/v1/orders/{ref}/test-pay/"); return ref
def advance(user, ref, *steps):
    c = client_for(user)
    for s in steps: r = c.post(f"/api/v1/provider/orders/{ref}/advance/", {"to": s}, format="json")
    return r
FULL = ["PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS", "DELIVERED"]
def lines(ref, qty=None):
    o = Order.objects.get(reference=ref); return [{"item_id": i.id, "received_qty": i.quantity if qty is None else qty} for i in o.items.all()]

def test_provider_cannot_skip_or_touch_other_providers_orders(world, crew):
    ref = place(world)
    assert advance(crew["pm"], ref, "DELIVERED").status_code == 400            # PAID -> DELIVERED illegal
    assert advance(crew["po"], ref, "PROVIDER_CONFIRMED").status_code == 404    # not their order
    assert advance(world["user"], ref, "PROVIDER_CONFIRMED").status_code == 404 # supporters are not providers

def test_provider_rejection_returns_stock(world, crew):
    ref = place(world); world["ok"].refresh_from_db(); assert world["ok"].available_qty == 3
    assert advance(crew["pm"], ref, "PROVIDER_REJECTED").json()["status"] == "PROVIDER_REJECTED"
    world["ok"].refresh_from_db(); assert world["ok"].available_qty == 5

def test_delivery_address_only_for_accepted_provider(world, crew):
    ref = place(world); pc = client_for(crew["pm"])
    assert "SECRET ROAD" not in pc.get("/api/v1/provider/orders/").content.decode()
    advance(crew["pm"], ref, "PROVIDER_CONFIRMED")
    assert "SECRET ROAD" in pc.get("/api/v1/provider/orders/").content.decode()
    assert "SECRET ROAD" not in client_for(world["user"]).get(f"/api/v1/orders/{ref}/").content.decode()

def test_delivered_is_not_received(world, crew):
    ref = place(world); advance(crew["pm"], ref, *FULL)
    j = client_for(world["user"]).get(f"/api/v1/orders/{ref}/").json()
    assert j["provider_delivery"]["marked"] is True and j["shelter_receipt"] is None and j["feeding_report"] is None

def test_receipt_rules(world, crew):
    ref = place(world); c = client_for(crew["sm"]); body = {"lines": lines(ref), "condition": "OK"}
    assert c.post(f"/api/v1/shelter/orders/{ref}/receipt/", body, format="json").status_code == 400   # not delivered yet
    advance(crew["pm"], ref, *FULL)
    assert client_for(world["user"]).post(f"/api/v1/shelter/orders/{ref}/receipt/", body, format="json").status_code == 404
    assert client_for(world["other"]).post(f"/api/v1/shelter/orders/{ref}/receipt/", body, format="json").status_code == 404
    assert c.post(f"/api/v1/shelter/orders/{ref}/receipt/", {"lines": lines(ref, 9), "condition": "OK"}, format="json").status_code == 400
    r = c.post(f"/api/v1/shelter/orders/{ref}/receipt/", {"lines": lines(ref, 1), "condition": "DAMAGED", "notes": "one bag torn"}, format="json")
    j = r.json(); assert r.status_code == 201 and j["status"] == "SHELTER_RECEIVED" and j["shelter_receipt"]["has_discrepancy"]
    assert c.post(f"/api/v1/shelter/orders/{ref}/receipt/", body, format="json").status_code == 400   # only once

def test_feeding_report_needs_receipt_then_full_journey(world, crew):
    ref = place(world); sc = client_for(crew["sm"]); advance(crew["pm"], ref, *FULL)
    assert sc.post(f"/api/v1/shelter/orders/{ref}/feeding-report/", {"notes": "x"}, format="multipart").status_code == 400
    sc.post(f"/api/v1/shelter/orders/{ref}/receipt/", {"lines": lines(ref), "condition": "OK"}, format="json")
    r = sc.post(f"/api/v1/shelter/orders/{ref}/feeding-report/", {"notes": "All dogs fed at 6pm", "photos": [photo()]}, format="multipart")
    j = r.json(); assert r.status_code == 201 and j["status"] == "FEEDING_REPORTED" and len(j["feeding_report"]["photos"]) == 1
    assert "not independent proof" in j["feeding_report"]["what_this_shows"]
    owner = client_for(world["user"]).get(f"/api/v1/orders/{ref}/").json()
    assert owner["shelter_receipt"]["has_discrepancy"] is False and owner["feeding_report"]["notes"] == "All dogs fed at 6pm"
    imp = client_for(world["user"]).get("/api/v1/me/impact/").json()
    assert imp == {"orders_paid": 1, "confirmed_receipts": 1, "shelters_supported": 1, "units_received": 2, "feeding_reports": 1}

def test_impact_counts_only_confirmed_records(world, crew):
    ref = place(world); advance(crew["pm"], ref, *FULL)       # delivered but never received by the shelter
    imp = client_for(world["user"]).get("/api/v1/me/impact/").json()
    assert imp["orders_paid"] == 1 and imp["confirmed_receipts"] == 0 and imp["shelters_supported"] == 0

def _report(world, crew, files):
    ref = place(world); advance(crew["pm"], ref, *FULL); sc = client_for(crew["sm"])
    sc.post(f"/api/v1/shelter/orders/{ref}/receipt/", {"lines": lines(ref), "condition": "OK"}, format="json")
    return ref, sc.post(f"/api/v1/shelter/orders/{ref}/feeding-report/", {"notes": "fed", "photos": files}, format="multipart")

def test_upload_rejects_fake_images_and_too_many(world, crew, settings):
    fake = SimpleUploadedFile("evil.jpg", b"<script>alert(1)</script>", content_type="image/jpeg")
    assert _report(world, crew, [fake])[1].json()["code"] == "bad_file_type"
    assert EvidenceFile.objects.count() == 0
    ref = Order.objects.get().reference; assert Order.objects.get().status == "SHELTER_RECEIVED"   # failed upload changed nothing
    settings.EVIDENCE_MAX_BYTES = 10
    r = client_for(crew["sm"]).post(f"/api/v1/shelter/orders/{ref}/feeding-report/", {"notes": "fed", "photos": [photo()]}, format="multipart")
    assert r.json()["code"] == "file_too_large"
    settings.EVIDENCE_MAX_BYTES = 5_000_000
    r = client_for(crew["sm"]).post(f"/api/v1/shelter/orders/{ref}/feeding-report/", {"notes": "fed", "photos": [photo() for _ in range(6)]}, format="multipart")
    assert r.json()["code"] == "too_many_files"

def test_exif_stripped_and_signed_url_access(world, crew, settings):
    ref, r = _report(world, crew, [photo(exif=True)]); assert r.status_code == 201
    f = EvidenceFile.objects.get(); stored = Image.open(settings.PRIVATE_MEDIA_ROOT / f.storage_name)
    assert len(stored.getexif()) == 0
    url = r.json()["feeding_report"]["photos"][0]["url"]
    ok = APIClient().get(url); assert ok.status_code == 200 and ok["Cache-Control"] == "private, no-store"
    assert APIClient().get(url[:-3] + "xyz/").status_code == 404                       # tampered
    assert APIClient().get(f"/api/v1/evidence/{f.storage_name}/").status_code == 404   # guessing a filename does nothing
    token = evidence.sign(f.id); time.sleep(1.1)
    settings.EVIDENCE_URL_TTL_SECONDS = 1
    assert APIClient().get(f"/api/v1/evidence/{token}/").status_code == 404            # expired

def test_shelter_orders_list_scoped_to_members(world, crew):
    ref = place(world)
    assert [o["reference"] for o in client_for(crew["sm"]).get("/api/v1/shelter/orders/").json()] == [ref]
    assert client_for(world["other"]).get("/api/v1/shelter/orders/").json() == []
