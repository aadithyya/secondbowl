"""Creates clearly labelled DEMO data for local development. Refuses to run in production or with DEBUG off."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from food.models import FoodListing, Suitability
from providers.models import FoodProvider, ProviderMember
from shelters.models import Shelter, ShelterMember
U = get_user_model()
class Command(BaseCommand):
    help = "Seed [DEMO] shelters, a provider, approved sample food and demo users (password demo-pass-123)."
    def handle(self, *a, **k):
        if settings.PRODUCTION or not settings.DEBUG: raise CommandError("seed_demo only runs in development")
        admin_g, _ = Group.objects.get_or_create(name="admin"); Group.objects.get_or_create(name="operations")
        adm, _ = U.objects.get_or_create(username="demo_admin", defaults={"is_staff": True}); adm.set_password("demo-pass-123"); adm.save(); adm.groups.add(admin_g)
        sup, _ = U.objects.get_or_create(username="demo_supporter"); sup.set_password("demo-pass-123"); sup.save()
        sh, _ = U.objects.get_or_create(username="demo_shelter"); sh.set_password("demo-pass-123"); sh.save()
        pr, _ = U.objects.get_or_create(username="demo_provider"); pr.set_password("demo-pass-123"); pr.save()
        shelters = [("demo-shelter-one", "[DEMO] Sample Shelter One", "Kayamkulam", "Alappuzha", 24, "Dry food and rice", "9am to 5pm"),
                    ("demo-shelter-two", "[DEMO] Sample Shelter Two", "Karunagappally", "Kollam", 40, "Boiled chicken and rice", "10am to 4pm")]
        for slug, name, loc, dist, dogs, need, hours in shelters:
            s, _ = Shelter.objects.get_or_create(slug=slug, defaults=dict(name=name, locality=loc, district=dist, dog_count=dogs, current_need=need,
                receiving_hours=hours, verification_status="VERIFIED", is_demo=True, description="Sample data for development only. Not a real shelter.",
                private_address="Demo address", private_phone="0000000000"))
            ShelterMember.objects.get_or_create(user=adm, shelter=s); ShelterMember.objects.get_or_create(user=sh, shelter=s)
        p, _ = FoodProvider.objects.get_or_create(name="[DEMO] Sample Kitchen", defaults=dict(verification_status="VERIFIED", fssai_license="DEMO",
            fulfillment_methods=["DIRECT_DELIVERY", "SHELTER_PICKUP", "MANUAL"]))
        ProviderMember.objects.get_or_create(user=adm, provider=p); ProviderMember.objects.get_or_create(user=pr, provider=p)
        for name, price, qty, label, ing, cat in [("Plain rice and chicken (no salt)", 12000, 20, "1 kg", "rice, boiled chicken", "Cooked meals"), ("Boiled egg and rice", 9000, 15, "1 kg", "rice, boiled egg", "Cooked meals"),
                                              ("Dry kibble sack", 45000, 8, "10 kg", "grain-free kibble", "Dry food")]:
            l, made = FoodListing.objects.get_or_create(provider=p, name=name, defaults=dict(is_demo=True, suitability_status=Suitability.DEMO_ONLY, preparation="Boiled in plain water, cooled, no oil.", seasoning="None", shelf_life_hours=24, cross_contamination="Cooked in a separate pot from human food.", category=cat, price_paise=price, available_qty=qty, quantity_label=label,
                ingredients=ing, storage_info="Keep cool and dry. Use within 24 hours if cooked."))
        self.stdout.write("demo data ready: demo_supporter, demo_shelter, demo_provider, demo_admin, password demo-pass-123")
