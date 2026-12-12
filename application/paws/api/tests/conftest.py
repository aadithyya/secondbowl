import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient
from food.models import FoodListing, Suitability
from providers.models import FoodProvider
from shelters.models import Shelter
U = get_user_model()
def _admin(name="rev", role="admin"):
    u = U.objects.create_user(name, password="x", is_staff=True); u.groups.add(Group.objects.get_or_create(name=role)[0]); return u
@pytest.fixture
def world(db):
    s = Shelter.objects.create(name="Happy Tails", slug="happy-tails", locality="Kayamkulam", district="Alappuzha",
        verification_status="VERIFIED", current_need="Rice and chicken", private_address="SECRET ROAD 1", private_phone="9999999999")
    Shelter.objects.create(name="Unverified", slug="unverified", locality="X", district="Y")
    p = FoodProvider.objects.create(name="Kitchen A", verification_status="VERIFIED", fulfillment_methods=["DIRECT_DELIVERY", "SHELTER_PICKUP"])
    ok = FoodListing.objects.create(provider=p, name="Plain rice and chicken", price_paise=12000, quantity_label="1 kg",
        available_qty=5, ingredients="rice, chicken", suitability_status=Suitability.APPROVED)
    pending = FoodListing.objects.create(provider=p, name="Biryani", price_paise=15000, quantity_label="1 kg",
        available_qty=5, ingredients="rice, spices, onion")
    from food.models import FoodCriteriaSignoff, SuitabilityReview
    root = U.objects.create_superuser("fixture_root", "r@x.com", "x")
    FoodCriteriaSignoff.objects.create(version="test-v1", signed_by_name="Test Vet", qualification="BVSc", reference="test", recorded_by=root)
    SuitabilityReview.objects.create(listing=ok, reviewer=root, decision="APPROVED", guidance_reference="test", checklist={}, criteria_version="test-v1", provisional=False)
    return dict(shelter=s, provider=p, ok=ok, pending=pending, user=U.objects.create_user("a", password="x"),
                other=U.objects.create_user("b", password="x"), staff=_admin())
def client_for(user):
    c = APIClient(); c.force_authenticate(user); return c
@pytest.fixture
def body(world):
    return lambda **kw: {"shelter": "happy-tails", "fulfillment_method": "DIRECT_DELIVERY",
                         "items": [{"listing_id": world["ok"].id, "quantity": 2}], **kw}

@pytest.fixture(autouse=True)
def _fresh_throttle_cache():
    from django.core.cache import cache; cache.clear(); yield; cache.clear()
