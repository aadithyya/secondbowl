from django.conf import settings
from django.db import models
class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=40, blank=True); category = models.CharField(max_length=30, default="orders", db_index=True)
    title = models.CharField(max_length=120); body = models.CharField(max_length=300, blank=True); link = models.CharField(max_length=200, blank=True)
    dedupe_key = models.CharField(max_length=80, blank=True)       # retried events must not notify twice
    read_at = models.DateTimeField(null=True, blank=True); created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-id"]
        constraints = [models.UniqueConstraint(fields=["user", "dedupe_key"], condition=~models.Q(dedupe_key=""), name="uniq_notification_dedupe")]
class NotificationPreference(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_prefs")
    category = models.CharField(max_length=30); in_app = models.BooleanField(default=True); email = models.BooleanField(default=True)
    class Meta: unique_together = [("user", "category")]
class NotificationDelivery(models.Model):
    """An email waiting to be sent. The worker sends it, retries with a growing delay, and gives up after five tries."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_deliveries")
    category = models.CharField(max_length=30); subject = models.CharField(max_length=120); body = models.CharField(max_length=600); link = models.CharField(max_length=200, blank=True)
    dedupe_key = models.CharField(max_length=80, blank=True); status = models.CharField(max_length=8, default="PENDING", db_index=True)   # PENDING, SENT, FAILED
    attempts = models.PositiveSmallIntegerField(default=0); last_error = models.CharField(max_length=300, blank=True)
    next_attempt_at = models.DateTimeField(auto_now_add=True); created_at = models.DateTimeField(auto_now_add=True); sent_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "dedupe_key"], condition=~models.Q(dedupe_key=""), name="uniq_delivery_dedupe")]
