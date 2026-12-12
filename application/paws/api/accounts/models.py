from django.conf import settings
from django.db import models
class UserSettings(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="prefs")
    email_notifications = models.BooleanField(default=True)   # only matters once email delivery is switched on
class DeletionRequest(models.Model):
    """A person asks to have their account removed. Orders are kept for financial records; personal details are anonymised by an admin."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="deletion_requests")
    note = models.CharField(max_length=300, blank=True); status = models.CharField(max_length=10, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True); processed_at = models.DateTimeField(null=True, blank=True)
