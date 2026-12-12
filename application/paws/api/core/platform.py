from django.conf import settings
METHODS = ("SHELTER_PICKUP", "DIRECT_DELIVERY", "MANUAL")
def defaults(): return {"fulfillment_fees_paise": dict(settings.FULFILLMENT_FEES_PAISE), "tax_rate_percent": settings.TAX_RATE_PERCENT, "unpaid_order_minutes": settings.UNPAID_ORDER_MINUTES}
def get_config():
    from .models import PlatformSetting
    cfg = defaults()
    for s in PlatformSetting.objects.all(): cfg[s.key] = s.value
    return cfg
def _whole(v, lo, hi): return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi
def validate_config(d):
    """Returns (clean_changes, error_message)."""
    clean = {}
    if "fulfillment_fees_paise" in d:
        f = d["fulfillment_fees_paise"]
        if not isinstance(f, dict) or set(f) - set(METHODS): return None, "Fees can be set for SHELTER_PICKUP, DIRECT_DELIVERY and MANUAL only"
        out = dict(get_config()["fulfillment_fees_paise"])
        for k, v in f.items():
            if not _whole(v, 0, 100000): return None, "Each fee must be a whole number of paise from 0 to 100000"
            out[k] = v
        clean["fulfillment_fees_paise"] = out
    if "tax_rate_percent" in d:
        if not _whole(d["tax_rate_percent"], 0, 28): return None, "Tax rate must be a whole number from 0 to 28"
        clean["tax_rate_percent"] = d["tax_rate_percent"]
    if "unpaid_order_minutes" in d:
        if not _whole(d["unpaid_order_minutes"], 5, 1440): return None, "Unpaid-order window must be 5 to 1440 minutes"
        clean["unpaid_order_minutes"] = d["unpaid_order_minutes"]
    return (clean, "") if clean else (None, "Nothing to change")
