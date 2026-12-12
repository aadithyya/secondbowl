from django.db import models
from core.choices import Verification
class Shelter(models.Model):
    name = models.CharField(max_length=120); slug = models.SlugField(unique=True)
    locality = models.CharField(max_length=80); district = models.CharField(max_length=60)
    description = models.TextField(blank=True)
    verification_status = models.CharField(max_length=10, choices=Verification.choices, default=Verification.PENDING)
    dog_count = models.PositiveIntegerField(null=True, blank=True)
    current_need = models.CharField(max_length=200, blank=True)
    receiving_hours = models.CharField(max_length=120, blank=True)
    cover_image = models.CharField(max_length=64, blank=True)   # file name under public media
    private_address = models.TextField(blank=True)      # never serialized publicly
    private_phone = models.CharField(max_length=30, blank=True)
    contact_email = models.CharField(max_length=120, blank=True)           # private
    delivery_instructions = models.CharField(max_length=500, blank=True)   # private: shown only to the kitchen that accepted an order, and to staff
    is_demo = models.BooleanField(default=False)
    def __str__(self): return self.name
from django.conf import settings
class ShelterMember(models.Model):
    ROLES = (("owner", "Owner"), ("representative", "Representative"))
    """Authorised representative of a shelter (can confirm receipts, file feeding reports)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    shelter = models.ForeignKey(Shelter, on_delete=models.CASCADE, related_name="members")
    role = models.CharField(max_length=14, choices=ROLES, default="owner")   # owners can request verified-detail changes and manage representatives
    class Meta: unique_together = [("user", "shelter")]
from core.models import AppendOnlyModel
class SavedShelter(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_shelters")
    shelter = models.ForeignKey(Shelter, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: unique_together = [("user", "shelter")]
class ShelterChangeRequest(models.Model):
    """A verified shelter asked to change a verified detail. The old value stays live until staff approve."""
    shelter = models.ForeignKey(Shelter, on_delete=models.CASCADE, related_name="change_requests")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    changes = models.JSONField(default=dict); previous = models.JSONField(default=dict)
    status = models.CharField(max_length=10, default="PENDING"); reviewer_notes = models.CharField(max_length=500, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True); decided_at = models.DateTimeField(null=True, blank=True)
class ShelterDocument(AppendOnlyModel):
    change_request = models.ForeignKey(ShelterChangeRequest, null=True, blank=True, on_delete=models.PROTECT, related_name="documents")
    shelter = models.ForeignKey(Shelter, on_delete=models.PROTECT, related_name="documents")
    storage_name = models.CharField(max_length=64); content_type = models.CharField(max_length=20)
    sha256 = models.CharField(max_length=64); created_at = models.DateTimeField(auto_now_add=True)
class ShelterVerification(AppendOnlyModel):
    shelter = models.ForeignKey(Shelter, on_delete=models.PROTECT, related_name="verifications")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=10); notes = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
