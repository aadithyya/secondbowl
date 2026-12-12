"""Reviewer aids. NONE of this approves anything: a person must review every listing against criteria that a qualified person has signed off.
The ingredient list below is only a prompt to look closer; it is incomplete and it can be wrong."""
import re
RISKY = ["onion", "garlic", "chive", "leek", "chocolate", "cocoa", "coffee", "caffeine", "tea", "grape", "raisin", "sultana", "currant", "xylitol", "macadamia", "avocado",
         "nutmeg", "alcohol", "wine", "beer", "rum", "whisky", "salt", "masala", "chilli", "chili", "spice", "pepper", "bone", "sauce", "sugar", "yeast", "dough"]
def risk_flags(*texts):
    blob = " ".join(t or "" for t in texts).lower()
    return sorted({w for w in RISKY if re.search(rf"\b{w}", blob)})
def required_gaps(l):
    """Safety information the server insists on before a listing can be approved (and a kitchen must give when creating one)."""
    gaps = []
    if not (l.ingredients or "").strip(): gaps.append("ingredients")
    if not (l.preparation or "").strip(): gaps.append("preparation")
    if not (l.seasoning or "").strip(): gaps.append("salt and seasoning")
    if not (l.storage_info or "").strip(): gaps.append("storage")
    if not l.shelf_life_hours: gaps.append("shelf life")
    if not (l.cross_contamination or "").strip(): gaps.append("cross-contamination")
    if not (l.quantity_label or "").strip(): gaps.append("quantity")
    return gaps
missing_info = required_gaps
