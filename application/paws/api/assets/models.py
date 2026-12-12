import uuid
from django.conf import settings
from django.db import models
class MediaAsset(models.Model):
    """One uploaded image with its sizes. Public kinds are held privately until a staff member approves them."""
    class Kind(models.TextChoices):
        SHELTER_PROFILE = "SHELTER_PROFILE"; SHELTER_COVER = "SHELTER_COVER"; FOOD_PHOTO = "FOOD_PHOTO"; PROVIDER_PROFILE = "PROVIDER_PROFILE"
        FEEDING_EVIDENCE = "FEEDING_EVIDENCE"; DISPUTE_ATTACHMENT = "DISPUTE_ATTACHMENT"
    class Status(models.TextChoices):
        PENDING = "PENDING"; APPROVED = "APPROVED"; REJECTED = "REJECTED"; REMOVED = "REMOVED"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=20, choices=Kind.choices); status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    public = models.BooleanField(default=False)          # True only while approved and published
    shelter = models.ForeignKey("shelters.Shelter", null=True, blank=True, on_delete=models.CASCADE, related_name="assets")
    listing = models.ForeignKey("food.FoodListing", null=True, blank=True, on_delete=models.CASCADE, related_name="assets")
    provider = models.ForeignKey("providers.FoodProvider", null=True, blank=True, on_delete=models.CASCADE, related_name="assets")
    report = models.ForeignKey("receipts.FeedingReport", null=True, blank=True, on_delete=models.CASCADE, related_name="assets")
    dispute_message = models.ForeignKey("orders.DisputeMessage", null=True, blank=True, on_delete=models.CASCADE, related_name="assets")
    variants = models.JSONField(default=dict)            # {"thumb": key, "medium": key, "large": key}
    width = models.PositiveIntegerField(default=0); height = models.PositiveIntegerField(default=0); sha256 = models.CharField(max_length=64, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    moderated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    moderated_at = models.DateTimeField(null=True, blank=True); moderation_note = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: indexes = [models.Index(fields=["kind", "status"])]
