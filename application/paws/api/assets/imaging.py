"""Decode, validate, re-encode. Only pixels are kept, so EXIF, GPS and any embedded text never reach storage. Makes three WebP sizes."""
import hashlib, io
from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError
from orders.services import OrderError
WIDTHS = {"thumb": 320, "medium": 800, "large": 1280}
def process_image(upload):
    limit = settings.EVIDENCE_MAX_BYTES; raw = upload.read(limit + 1)
    if len(raw) > limit: raise OrderError("file_too_large", "Each photo must be under 5 MB")
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format not in ("JPEG", "PNG", "WEBP"): raise OrderError("bad_file_type", "Only JPEG, PNG or WebP photos are allowed")
        if img.width * img.height > 40_000_000: raise OrderError("file_too_large", "Image dimensions too large")
        img.load(); img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P") and ("transparency" in img.info or "A" in img.mode):
            rgba = img.convert("RGBA"); flat = Image.new("RGB", rgba.size, (255, 255, 255)); flat.paste(rgba, mask=rgba.split()[-1]); img = flat
        else: img = img.convert("RGB")
    except (UnidentifiedImageError, OSError): raise OrderError("bad_file_type", "That file is not a valid photo")
    clean = Image.frombytes("RGB", img.size, img.tobytes()); variants = {}
    for name, w in WIDTHS.items():
        v = clean if clean.width <= w else clean.resize((w, max(1, round(clean.height * w / clean.width))), Image.LANCZOS)
        out = io.BytesIO(); v.save(out, "WEBP", quality=82, method=4); variants[name] = out.getvalue()
    return variants, clean.size, hashlib.sha256(raw).hexdigest()
