/** Keep in step with CATEGORIES and ACTION_KINDS in api/orders/disputes.py. */
export const DISPUTE_CATEGORIES: Record<string, string> = { MISSING_FOOD: "Missing food", WRONG_QUANTITY: "Incorrect quantity", DAMAGED_FOOD: "Damaged food", FAILED_DELIVERY: "Failed delivery", FOOD_QUALITY: "Food-quality concern",
  PROVIDER_REJECTION: "Kitchen rejected the order", SHELTER_RECEIVING: "Shelter receiving problem", PAYMENT: "Payment problem", OTHER: "Something else" };
export const ACTION_KINDS: Record<string, string> = { REFUND_STARTED: "Refund started", KITCHEN_FOLLOW_UP: "Kitchen asked to follow up", SHELTER_FOLLOW_UP: "Shelter asked to follow up", NO_ACTION: "No further action" };
