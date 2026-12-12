from django.db import models
from core.choices import Verification
class FoodProvider(models.Model):
    name = models.CharField(max_length=120)
    verification_status = models.CharField(max_length=10, choices=Verification.choices, default=Verification.PENDING)
    fssai_license = models.CharField(max_length=40, blank=True)   # checked manually by an admin
    fulfillment_methods = models.JSONField(default=list)   # subset of SHELTER_PICKUP, DIRECT_DELIVERY, MANUAL
    service_areas = models.JSONField(default=list)         # districts served; empty means everywhere
    contact_phone = models.CharField(max_length=30, blank=True); contact_email = models.CharField(max_length=120, blank=True)
    address = models.CharField(max_length=300, blank=True); business_details = models.TextField(blank=True)
    def __str__(self): return self.name
from django.conf import settings
class ProviderMember(models.Model):
    ROLES = (("owner", "Owner"), ("representative", "Representative"))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    provider = models.ForeignKey(FoodProvider, on_delete=models.CASCADE, related_name="members")
    role = models.CharField(max_length=14, choices=ROLES, default="owner")
    class Meta: unique_together = [("user", "provider")]
from core.models import AppendOnlyModel
class ProviderVerification(AppendOnlyModel):
    provider = models.ForeignKey(FoodProvider, on_delete=models.PROTECT, related_name="verifications")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=10); notes = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class ProviderChangeRequest(models.Model):
    """A verified kitchen asked to change its business name or FSSAI number. The old value stays live until staff approve."""
    provider = models.ForeignKey(FoodProvider, on_delete=models.CASCADE, related_name="change_requests")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    changes = models.JSONField(default=dict); previous = models.JSONField(default=dict)
    status = models.CharField(max_length=10, default="PENDING"); reviewer_notes = models.CharField(max_length=500, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True); decided_at = models.DateTimeField(null=True, blank=True)
