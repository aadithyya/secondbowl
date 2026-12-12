from django.conf import settings
from django.db import models
from core.models import AppendOnlyModel
from orders.models import Order, OrderItem
class Condition(models.TextChoices):
    OK = "OK"; DAMAGED = "DAMAGED"; MISSING_ITEMS = "MISSING_ITEMS"; OTHER = "OTHER"
class ShelterReceipt(AppendOnlyModel):
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="shelter_receipt")
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    condition = models.CharField(max_length=16, choices=Condition.choices); notes = models.CharField(max_length=500, blank=True)
    has_discrepancy = models.BooleanField(default=False); received_at = models.DateTimeField(auto_now_add=True)
class ShelterReceiptLine(AppendOnlyModel):
    receipt = models.ForeignKey(ShelterReceipt, on_delete=models.PROTECT, related_name="lines")
    item = models.ForeignKey(OrderItem, on_delete=models.PROTECT); received_qty = models.PositiveIntegerField()
class FeedingReport(AppendOnlyModel):
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="feeding_report")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    notes = models.CharField(max_length=1000); created_at = models.DateTimeField(auto_now_add=True)
class EvidenceFile(AppendOnlyModel):
    report = models.ForeignKey(FeedingReport, on_delete=models.PROTECT, related_name="files")
    storage_name = models.CharField(max_length=64); content_type = models.CharField(max_length=20)
    size = models.PositiveIntegerField(); sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
