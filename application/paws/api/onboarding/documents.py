from django.core import signing
from receipts import evidence
from orders.services import OrderError
SALT = "paws-doc-v1"
def sanitize_document(upload):
    head = upload.read(5); upload.seek(0)
    if head == b"%PDF-":
        raw = upload.read(evidence.settings.EVIDENCE_MAX_BYTES + 1)
        if len(raw) > evidence.settings.EVIDENCE_MAX_BYTES: raise OrderError("file_too_large", "Each document must be under 5 MB")
        return raw, "application/pdf", "pdf"
    return evidence.sanitize(upload)
def sign(i): return signing.dumps({"d": i}, salt=SALT)
def unsign(t): return signing.loads(t, salt=SALT, max_age=evidence.settings.EVIDENCE_URL_TTL_SECONDS)["d"]

def store_document(data, ext):
    """Verification documents are private objects, kept through the same storage adapter as photos."""
    import hashlib, uuid
    from assets.storage import get_storage
    key = f"documents/{uuid.uuid4().hex}.{ext}"; ctype = {"pdf": "application/pdf", "jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[ext]
    get_storage().put(key, data, ctype, False); return key, hashlib.sha256(data).hexdigest()
def read_document(name):
    from django.conf import settings
    from assets.storage import get_storage
    if "/" not in name: return (settings.PRIVATE_MEDIA_ROOT / name).read_bytes()      # older documents, stored before the storage adapter
    return get_storage().get(name, False)
