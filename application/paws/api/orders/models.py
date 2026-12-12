import uuid
from django.conf import settings
from django.db import models
from core.models import AppendOnlyModel
from food.models import FoodListing
from providers.models import FoodProvider
from shelters.models import Shelter
from .state_machine import transition
def new_ref(): return "SB-" + uuid.uuid4().hex[:8].upper()   # older orders keep their PAWS- references
class Order(models.Model):
    reference = models.CharField(max_length=20, unique=True, default=new_ref)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    shelter = models.ForeignKey(Shelter, on_delete=models.PROTECT)
    provider = models.ForeignKey(FoodProvider, on_delete=models.PROTECT)
    status = models.CharField(max_length=30, default="DRAFT")
    fulfillment_method = models.CharField(max_length=20)
    subtotal_paise = models.PositiveIntegerField(default=0); delivery_fee_paise = models.PositiveIntegerField(default=0)
    tax_paise = models.PositiveIntegerField(default=0); total_paise = models.PositiveIntegerField(default=0)
    idempotency_key = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True); updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "idempotency_key"], name="uniq_user_idempotency")]
    def apply(self, new, actor, note=""):
        """The only way status changes: validated by the state machine, logged as an event."""
        old, scratch = self.status, []
        self.status = transition(old, new, scratch, actor, note)
        self.save(update_fields=["status", "updated_at"])
        OrderEvent.objects.create(order=self, from_status=old, to_status=new, actor=actor, note=note)
        from notifications.services import on_order_event
        on_order_event(self, new, note)
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    listing = models.ForeignKey(FoodListing, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(); unit_price_paise = models.PositiveIntegerField()   # price snapshot
class OrderEvent(AppendOnlyModel):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="events")
    from_status = models.CharField(max_length=30); to_status = models.CharField(max_length=30)
    actor = models.CharField(max_length=60); note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
class Payment(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    gateway = models.CharField(max_length=20); gateway_ref = models.CharField(max_length=80, unique=True)
    amount_paise = models.PositiveIntegerField(); created_at = models.DateTimeField(auto_now_add=True)

class Dispute(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="disputes")
    opened_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    reason = models.CharField(max_length=500); status = models.CharField(max_length=10, default="OPEN")
    resolution = models.CharField(max_length=10, blank=True); notes = models.CharField(max_length=500, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True); resolved_at = models.DateTimeField(null=True, blank=True)
    category = models.CharField(max_length=24, default="OTHER"); opened_by_role = models.CharField(max_length=10, default="supporter")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    updated_at = models.DateTimeField(auto_now=True)      # status: OPEN, IN_REVIEW, WAITING (for the other party), RESOLVED

class DisputeMessage(AppendOnlyModel):
    """Visible to everyone involved in the order. Never edited."""
    dispute = models.ForeignKey(Dispute, on_delete=models.PROTECT, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    role = models.CharField(max_length=10); body = models.CharField(max_length=2000); created_at = models.DateTimeField(auto_now_add=True)
class DisputeNote(AppendOnlyModel):
    """Internal. Staff only. Never shown to supporters, shelters or kitchens."""
    dispute = models.ForeignKey(Dispute, on_delete=models.PROTECT, related_name="internal_notes")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    body = models.CharField(max_length=2000); created_at = models.DateTimeField(auto_now_add=True)
class DisputeEvent(AppendOnlyModel):
    """Status history."""
    dispute = models.ForeignKey(Dispute, on_delete=models.PROTECT, related_name="events")
    actor = models.CharField(max_length=60); kind = models.CharField(max_length=20)
    from_status = models.CharField(max_length=12, blank=True); to_status = models.CharField(max_length=12, blank=True)
    note = models.CharField(max_length=200, blank=True); created_at = models.DateTimeField(auto_now_add=True)
class DisputeAction(AppendOnlyModel):
    """What was done about it: a refund started, a follow-up asked of the kitchen or shelter, or a decision that nothing more is needed."""
    dispute = models.ForeignKey(Dispute, on_delete=models.PROTECT, related_name="actions")
    kind = models.CharField(max_length=20); notes = models.CharField(max_length=500, blank=True); amount_paise = models.PositiveIntegerField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"); created_at = models.DateTimeField(auto_now_add=True)
