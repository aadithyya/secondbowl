import io
import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient
from core.models import AuditLog
from providers.models import FoodProvider, ProviderMember
from shelters.models import ShelterMember
from .conftest import client_for
from .test_hardening import mk
U = get_user_model()

@pytest.fixture(autouse=True)
def media_dirs(settings, tmp_path): settings.PUBLIC_MEDIA_ROOT = tmp_path / "pub"; settings.PRIVATE_MEDIA_ROOT = tmp_path / "priv"

@pytest.fixture
def crew(world):
    sm, pm, po = (U.objects.create_user(n, password="x") for n in ("sm", "pm", "po"))
    ShelterMember.objects.create(user=sm, shelter=world["shelter"]); ProviderMember.objects.create(user=pm, provider=world["provider"])
    other = FoodProvider.objects.create(name="Other", verification_status="VERIFIED", fulfillment_methods=["MANUAL"]); ProviderMember.objects.create(user=po, provider=other)
    return dict(sm=sm, pm=pm, po=po)

def jpeg(size=(3000, 2000), exif=True, fmt="JPEG"):
    im, buf = Image.new("RGB", size, (200, 120, 60)), io.BytesIO()
    if exif and fmt == "JPEG":
        e = Image.Exif(); e[0x010F] = "SecretCam"; e[0x0112] = 6; im.save(buf, "JPEG", exif=e.tobytes())
    else: im.save(buf, fmt)
    return SimpleUploadedFile("p.jpg", buf.getvalue(), content_type="image/jpeg")

def test_shelter_photo_is_cleaned_shrunk_and_public(world, crew, settings):
    r = client_for(crew["sm"]).post("/api/v1/shelter/happy-tails/photo/", {"photo": jpeg()}, format="multipart"); assert r.status_code == 200
    url = r.json()["cover_url"]; name = url.rsplit("/", 1)[1]; saved = Image.open(settings.PUBLIC_MEDIA_ROOT / name)
    assert saved.format == "WEBP" and max(saved.size) <= 1280 and len(saved.getexif()) == 0 and saved.size[0] < saved.size[1]     # rotated by EXIF, then metadata gone
    assert APIClient().get("/api/v1/shelters/happy-tails/").json()["cover_url"] == url
    got = APIClient().get(url); assert got.status_code == 200 and got["Content-Type"] == "image/webp"

def test_photo_upload_rules(world, crew, settings):
    c = client_for(crew["sm"])
    assert client_for(world["user"]).post("/api/v1/shelter/happy-tails/photo/", {"photo": jpeg()}, format="multipart").status_code == 404   # not a member
    assert c.post("/api/v1/shelter/happy-tails/photo/", {"photo": SimpleUploadedFile("x.jpg", b"<script>")}, format="multipart").json()["code"] == "bad_file_type"
    assert c.post("/api/v1/shelter/happy-tails/photo/", {}, format="multipart").json()["code"] == "photo_required"
    settings.EVIDENCE_MAX_BYTES = 100; assert c.post("/api/v1/shelter/happy-tails/photo/", {"photo": jpeg()}, format="multipart").json()["code"] == "file_too_large"

def test_media_route_serves_only_generated_names(world, crew, settings):
    settings.PUBLIC_MEDIA_ROOT.mkdir(parents=True, exist_ok=True); (settings.PUBLIC_MEDIA_ROOT / "notes.txt").write_text("secret")
    for bad in ["/media/notes.txt", "/media/../settings.py", "/media/abc.webp", "/media/%2e%2e/x.webp"]: assert APIClient().get(bad).status_code == 404, bad

def test_shelter_profile_edit_validated_scoped_audited(world, crew):
    c = client_for(crew["sm"])
    r = c.patch("/api/v1/shelter/happy-tails/profile/", {"current_need": "Rice and bowls", "receiving_hours": "8am to 2pm", "dog_count": 31}, format="json"); assert r.status_code == 200
    pub = APIClient().get("/api/v1/shelters/happy-tails/").json(); assert (pub["current_need"], pub["dog_count"]) == ("Rice and bowls", 31)
    for bad in ({"dog_count": -1}, {"dog_count": True}, {"current_need": "x" * 201}, {"description": 5}): assert c.patch("/api/v1/shelter/happy-tails/profile/", bad, format="json").status_code == 400, bad
    assert client_for(world["user"]).patch("/api/v1/shelter/happy-tails/profile/", {"current_need": "hack"}, format="json").status_code == 404
    assert AuditLog.objects.filter(action="shelter.profile_update").count() == 1

def test_shelter_mine_includes_pending_application_and_me_lists_roles(world, crew):
    sup = client_for(world["user"])
    sup.post("/api/v1/shelter-applications/", {"name": "Paws Haven", "locality": "A", "district": "B", "private_address": "x", "private_phone": "1", "documents": [SimpleUploadedFile("d.pdf", b"%PDF-1.4 x")]}, format="multipart")
    mine = sup.get("/api/v1/shelter/mine/").json(); assert [m["verification_status"] for m in mine] == ["PENDING"]
    me = client_for(crew["sm"]).get("/api/v1/auth/me/").json(); assert me["shelters"] == ["happy-tails"] and me["providers"] == []
    assert client_for(crew["pm"]).get("/api/v1/auth/me/").json()["providers"] == [world["provider"].id]

def test_listing_photo_provider_only_and_keeps_approval(world, crew):
    lid = world["ok"].id
    assert client_for(crew["po"]).post(f"/api/v1/provider/listings/{lid}/photo/", {"photo": jpeg((800, 600))}, format="multipart").status_code == 404
    r = client_for(crew["pm"]).post(f"/api/v1/provider/listings/{lid}/photo/", {"photo": jpeg((800, 600))}, format="multipart"); assert r.status_code == 200 and r.json()["photo_url"]
    world["ok"].refresh_from_db(); assert world["ok"].suitability_status == "APPROVED"
    assert APIClient().get("/api/v1/shelters/happy-tails/food/").json()[0]["photo_url"] == r.json()["photo_url"]
    assert [p["id"] for p in client_for(crew["pm"]).get("/api/v1/provider/mine/").json()] == [world["provider"].id]

def test_order_items_expose_ids_for_receipts(world):
    o = mk(world, "i1"); j = client_for(world["user"]).get(f"/api/v1/orders/{o.reference}/").json(); assert j["items"][0]["id"] == o.items.first().id

def test_listing_edit_rejects_bad_numbers(world, crew):
    c = client_for(crew["pm"]); url = f"/api/v1/provider/listings/{world['ok'].id}/"
    for bad in ({"price_paise": 0}, {"price_paise": "12"}, {"available_qty": -3}, {"available_qty": True}): assert c.patch(url, bad, format="json").status_code == 400, bad
    assert c.patch(url, {"price_paise": 13000, "available_qty": 7}, format="json").status_code == 200
