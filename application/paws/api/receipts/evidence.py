"""Private evidence handling: validate by content, strip metadata, store privately, sign short-lived URLs."""
import hashlib, io, uuid
from django.conf import settings
from django.core import signing
from PIL import Image, UnidentifiedImageError
from orders.services import OrderError
FORMATS = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png"), "WEBP": ("image/webp", "webp")}
SALT = "paws-evidence-v1"
def sanitize(upload):
    """Returns (bytes, content_type, ext). Re-encodes the pixels only, so EXIF/GPS and text chunks are dropped."""
    raw = upload.read(settings.EVIDENCE_MAX_BYTES + 1)
    if len(raw) > settings.EVIDENCE_MAX_BYTES: raise OrderError("file_too_large", "Each photo must be under 5 MB")
    try:
        img = Image.open(io.BytesIO(raw)); fmt = img.format
        if fmt not in FORMATS: raise OrderError("bad_file_type", "Only JPEG, PNG or WebP photos are allowed")
        if img.width * img.height > 40_000_000: raise OrderError("file_too_large", "Image dimensions too large")
        img.load()
        if img.mode not in ("RGB", "RGBA", "L"): img = img.convert("RGBA" if "transparency" in img.info or "A" in img.mode else "RGB")
        clean = Image.frombytes(img.mode, img.size, img.tobytes())   # pixels only: no EXIF, GPS or text chunks carried over
    except (UnidentifiedImageError, OSError): raise OrderError("bad_file_type", "That file is not a valid photo")
    out = io.BytesIO(); clean.save(out, fmt); ctype, ext = FORMATS[fmt]
    return out.getvalue(), ctype, ext
def store(data, ext):
    settings.PRIVATE_MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{ext}"; (settings.PRIVATE_MEDIA_ROOT / name).write_bytes(data)
    return name, hashlib.sha256(data).hexdigest()
def sign(file_id): return signing.dumps({"f": file_id}, salt=SALT)
def unsign(token, max_age=None):
    return signing.loads(token, salt=SALT, max_age=settings.EVIDENCE_URL_TTL_SECONDS if max_age is None else max_age)["f"]
def signed_url(file_id): return f"/api/v1/evidence/{sign(file_id)}/"
