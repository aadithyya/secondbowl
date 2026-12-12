from django.db import transaction
from orders.models import Order
from orders.services import OrderError
from .models import Condition, EvidenceFile, FeedingReport, ShelterReceipt, ShelterReceiptLine
from django.conf import settings

def shelter_order(user, ref):
    return Order.objects.select_for_update().filter(reference=ref, shelter__members__user=user).first()

@transaction.atomic
def confirm_receipt(user, ref, lines, condition, notes=""):
    order = shelter_order(user, ref)
    if not order: raise OrderError("not_found", "Order not found")
    if order.status != "DELIVERED": raise OrderError("not_deliverable", "Receipt can be confirmed only after the provider marks delivery")
    if condition not in Condition.values: raise OrderError("bad_condition", "Unknown condition")
    items = {i.id: i for i in order.items.all()}
    got = {l.get("item_id"): l.get("received_qty") for l in lines}
    if set(got) != set(items): raise OrderError("bad_lines", "Give a received quantity for every item")
    for iid, q in got.items():
        if not isinstance(q, int) or q < 0 or q > items[iid].quantity: raise OrderError("bad_quantity", "Received quantity must be between 0 and the ordered quantity")
    short = any(q < items[i].quantity for i, q in got.items())
    r = ShelterReceipt.objects.create(order=order, confirmed_by=user, condition=condition, notes=notes[:500],
                                      has_discrepancy=short or condition != Condition.OK)
    for iid, q in got.items(): ShelterReceiptLine.objects.create(receipt=r, item=items[iid], received_qty=q)
    order.apply("SHELTER_RECEIVED", f"shelter:{user.id}", "discrepancy" if r.has_discrepancy else "")
    return order

@transaction.atomic
def submit_feeding_report(user, ref, notes, uploads):
    order = shelter_order(user, ref)
    if not order: raise OrderError("not_found", "Order not found")
    if order.status != "SHELTER_RECEIVED": raise OrderError("receipt_first", "Confirm receipt before filing a feeding report")
    notes = (notes or "").strip()
    if not notes or len(notes) > 1000: raise OrderError("bad_notes", "Add a short note (up to 1000 characters)")
    if len(uploads) > settings.EVIDENCE_MAX_FILES: raise OrderError("too_many_files", "At most 5 photos per report")
    from assets import service as media
    from assets.models import MediaAsset
    prepared = media.prepare_uploads(list(uploads), settings.EVIDENCE_MAX_FILES)          # validate and re-encode everything before storing anything
    rep = FeedingReport.objects.create(order=order, submitted_by=user, notes=notes)
    for p in prepared: media.upload_private(MediaAsset.Kind.FEEDING_EVIDENCE, None, user, processed=p, report=rep)
    order.apply("FEEDING_REPORTED", f"shelter:{user.id}")
    return order
