from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from assets import service as media
from assets.models import MediaAsset
from core.choices import Verification
from food.models import Suitability, public_listings, serves
from .models import SavedShelter, Shelter
PUBLIC = ("name", "slug", "locality", "district", "description", "dog_count", "current_need", "receiving_hours")
def visible_shelters():
    """Verified shelters. Demo shelters are hidden wherever demo orders are off (always in production)."""
    qs = Shelter.objects.filter(verification_status=Verification.VERIFIED)
    return qs if settings.ALLOW_DEMO_ORDERS else qs.filter(is_demo=False)
def _img(view, prefix):
    return {f"{prefix}_url": view and view["src"], f"{prefix}_srcset": view and view["srcset"], f"{prefix}_width": view and view["width"], f"{prefix}_height": view and view["height"]}
def shelter_json(s):
    return {**{f: getattr(s, f) for f in PUBLIC}, "verified": True, "demo": s.is_demo, **_img(media.live_view(MediaAsset.Kind.SHELTER_COVER, s), "cover"), **_img(media.live_view(MediaAsset.Kind.SHELTER_PROFILE, s), "profile")}
def food_json(l):
    # Use the authoritative model flag, not a display status that could be stale.
    demo = bool(l.is_demo)
    return {"id": l.id, "name": l.name, "provider": l.provider.name, "price_paise": l.price_paise, "quantity_label": l.quantity_label,
            "available_qty": l.available_qty, "category": l.category, **_img(media.live_view(MediaAsset.Kind.FOOD_PHOTO, l), "photo"), "preparation": l.preparation, "seasoning": l.seasoning,
            "shelf_life_hours": l.shelf_life_hours, "cross_contamination": l.cross_contamination, "ingredients": l.ingredients, "storage_info": l.storage_info,
            "suitability": "Demo food, not veterinary approved" if demo else "Approved for dogs", "demo": demo, "fulfillment_methods": l.provider.fulfillment_methods}
class _Public(APIView): permission_classes = [AllowAny]
class ShelterList(_Public):
    def get(self, request): return Response([shelter_json(s) for s in visible_shelters()])
class ShelterDetail(_Public):
    def get(self, request, slug): return Response(shelter_json(get_object_or_404(visible_shelters(), slug=slug)))
class ShelterFood(_Public):
    def get(self, request, slug):
        s = get_object_or_404(visible_shelters(), slug=slug)
        return Response([food_json(l) for l in public_listings() if serves(l.provider, s)])
class ShelterFoodDetail(_Public):
    def get(self, request, slug, pk):
        s = get_object_or_404(visible_shelters(), slug=slug); l = get_object_or_404(public_listings(), pk=pk)
        if not serves(l.provider, s): return Response({"detail": "Not found."}, status=404)
        return Response(food_json(l))
class SavedList(APIView):
    def get(self, request):
        qs = visible_shelters().filter(savedshelter__user=request.user).order_by("-savedshelter__created_at"); return Response([shelter_json(s) for s in qs])
class SavedToggle(APIView):
    def put(self, request, slug):
        s = get_object_or_404(visible_shelters(), slug=slug)
        SavedShelter.objects.get_or_create(user=request.user, shelter=s); return Response({"saved": True})
    def delete(self, request, slug):
        SavedShelter.objects.filter(user=request.user, shelter__slug=slug).delete(); return Response({"saved": False})
