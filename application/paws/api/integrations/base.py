"""Provider integration interface. A real adapter may be added only after official developer documentation, commercial eligibility and
API access are confirmed for that provider. Nothing here calls any external service."""
class NotSupported(Exception): pass
class ProviderAdapter:
    key = "base"; label = "Base"; mock = False
    capabilities = ()
    def _no(self, what): raise NotSupported(f"{self.label} does not support {what}")
    def discover_restaurants(self, area): self._no("restaurant discovery")
    def get_menu(self, provider_ref): self._no("menu retrieval")
    def availability(self, provider_ref, item_ref): self._no("availability")
    def price(self, provider_ref, item_ref): self._no("price retrieval")
    def create_cart(self, provider_ref, items): self._no("cart creation")
    def place_order(self, cart): self._no("order placement")
    def order_status(self, external_ref): self._no("order status")
    def fulfillment_options(self, provider_ref): self._no("fulfilment options")
    def cancel(self, external_ref): self._no("cancellation")
class ManualAdapter(ProviderAdapter):
    """Kitchens manage their own listings and update order status in the kitchen portal. This is the only adapter connected to orders."""
    key, label, capabilities = "manual", "Manual (kitchen portal)", ("own menu", "own availability", "own prices", "manual status updates", "pickup or kitchen delivery or ops-arranged")
class MockAdapter(ProviderAdapter):
    """Development stand-in. Never a real provider and never selectable for a live kitchen."""
    key, label, mock, capabilities = "mock", "Mock (development only)", True, ()
REGISTRY = [ManualAdapter, MockAdapter]
PLANNED = [{"key": k, "label": l, "status": "not_connected", "note": "No partnership, permission or API access exists. Nothing is integrated."} for k, l in (("plenti", "Plenti"), ("swiggy", "Swiggy"), ("zomato", "Zomato"))]
def describe():
    return {"adapters": [{"key": a.key, "label": a.label, "mock": a.mock, "connected_to_orders": a is ManualAdapter, "capabilities": list(a.capabilities)} for a in REGISTRY], "planned": PLANNED}
