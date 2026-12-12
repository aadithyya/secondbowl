export const inr = (paise: number) => "₹" + (paise / 100).toLocaleString("en-IN", { minimumFractionDigits: paise % 100 ? 2 : 0, maximumFractionDigits: 2 });
export const STATUS_LABEL: Record<string, string> = {
  PENDING_PAYMENT: "Waiting for payment", PAYMENT_FAILED: "Payment failed", PAID: "Paid, waiting for the kitchen", PROVIDER_REJECTED: "Kitchen could not accept",
  PROVIDER_CONFIRMED: "Kitchen accepted", PREPARING: "Being prepared", FULFILLMENT_IN_PROGRESS: "On the way", DELIVERED: "Delivered, waiting for the shelter to confirm",
  SHELTER_RECEIVED: "Shelter confirmed receipt", FEEDING_REPORTED: "Feeding report shared", COMPLETED: "Completed", CANCELLED: "Cancelled",
  REFUND_PENDING: "Refund pending", REFUNDED: "Refunded", DISPUTED: "Under review" };
export const METHOD_LABEL: Record<string, string> = { SHELTER_PICKUP: "Shelter picks up", DIRECT_DELIVERY: "Kitchen delivers", MANUAL: "Arranged by our team" };
/** Every state the backend can return for a food listing. Keep in step with food/models.py (Suitability). */
export const SUITABILITY: Record<string, { label: string; cls: string; help: string }> = {
  APPROVED: { label: "Approved", cls: "ok", help: "A reviewer approved it. It can be ordered only if the food-safety criteria are signed off and the approval is not provisional." },
  PENDING_REVIEW: { label: "Waiting for review", cls: "wait", help: "A reviewer has not looked at it yet." },
  NEEDS_INFO: { label: "Needs more information", cls: "wait", help: "The reviewer asked the kitchen for more information." },
  REJECTED: { label: "Not approved", cls: "bad", help: "A reviewer decided it is not suitable." },
  SUSPENDED: { label: "Suspended", cls: "bad", help: "Stopped by SecondBowl, for example after a complaint." },
  UNAVAILABLE: { label: "Unavailable", cls: "wait", help: "A reviewer marked it unavailable." },
  DEMO_ONLY: { label: "Demo only", cls: "wait", help: "Sample data for testing. Never real food, never veterinary approved." } };
export const DISPUTE_STATUS: Record<string, string> = { OPEN: "Open", IN_REVIEW: "In review", WAITING: "Waiting for a reply", RESOLVED: "Resolved" };
export const when = (d: string | null) => (d ? new Date(d).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "");
