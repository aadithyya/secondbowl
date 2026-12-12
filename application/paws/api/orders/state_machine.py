"""Order state machine. Single source of truth for allowed transitions."""
from datetime import datetime, timezone

S = ["DRAFT","PENDING_PAYMENT","PAYMENT_FAILED","PAID","PROVIDER_REJECTED","PROVIDER_CONFIRMED",
     "PREPARING","FULFILLMENT_IN_PROGRESS","DELIVERED","SHELTER_RECEIVED","FEEDING_REPORTED",
     "COMPLETED","CANCELLED","REFUND_PENDING","REFUNDED","DISPUTED"]
ALLOWED = {
 "DRAFT":{"PENDING_PAYMENT","CANCELLED"},
 "PENDING_PAYMENT":{"PAID","PAYMENT_FAILED","CANCELLED"},
 "PAYMENT_FAILED":{"PENDING_PAYMENT","CANCELLED"},
 "PAID":{"PROVIDER_CONFIRMED","PROVIDER_REJECTED","REFUND_PENDING"},
 "PROVIDER_REJECTED":{"REFUND_PENDING"},
 "PROVIDER_CONFIRMED":{"PREPARING","REFUND_PENDING","DISPUTED"},
 "PREPARING":{"FULFILLMENT_IN_PROGRESS","REFUND_PENDING","DISPUTED"},
 "FULFILLMENT_IN_PROGRESS":{"DELIVERED","DISPUTED","REFUND_PENDING"},
 "DELIVERED":{"SHELTER_RECEIVED","DISPUTED"},
 "SHELTER_RECEIVED":{"FEEDING_REPORTED","COMPLETED","DISPUTED"},
 "FEEDING_REPORTED":{"COMPLETED","DISPUTED"},
 "DISPUTED":{"REFUND_PENDING","COMPLETED"},
 "REFUND_PENDING":{"REFUNDED"},
 "COMPLETED":set(),"CANCELLED":set(),"REFUNDED":set(),
}
class InvalidTransition(Exception): pass

def transition(state, new, events, actor, note=""):
    """Validate and append an immutable event; returns the new state."""
    if new not in ALLOWED.get(state, ()):
        raise InvalidTransition(f"{state} -> {new}")
    events.append({"from":state,"to":new,"actor":actor,"note":note,
                   "at":datetime.now(timezone.utc).isoformat()})
    return new
