from django.db import models
class AppendOnlyError(Exception): pass
class AppendOnlyModel(models.Model):
    """Rows can be created but never changed or deleted (audit-style records)."""
    class Meta: abstract = True
    def save(self, *a, **k):
        if self.pk: raise AppendOnlyError(f"{type(self).__name__} is append-only")
        super().save(*a, **k)
    def delete(self, *a, **k): raise AppendOnlyError(f"{type(self).__name__} is append-only")
class AuditLog(AppendOnlyModel):
    """Who did what to which record. Written by services, never edited."""
    actor = models.CharField(max_length=60); action = models.CharField(max_length=60); target = models.CharField(max_length=80)
    detail = models.JSONField(default=dict); created_at = models.DateTimeField(auto_now_add=True)
def audit(actor, action, target, **detail):
    return AuditLog.objects.create(actor=actor, action=action, target=target, detail=detail)

class PlatformSetting(models.Model):
    """Admin-editable overrides of fees, tax and timeouts. Missing keys fall back to config/settings.py."""
    key = models.CharField(max_length=40, unique=True); value = models.JSONField(); updated_at = models.DateTimeField(auto_now=True)

class JobRun(models.Model):
    """One run of a background job, so staff can see whether the worker is alive and what it did."""
    name = models.CharField(max_length=60, db_index=True); started_at = models.DateTimeField(); finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, default="running"); detail = models.CharField(max_length=300, blank=True)
