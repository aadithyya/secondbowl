import hashlib, hmac
def sign_body(raw: bytes, secret: str) -> str: return hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
def verify_signature(raw: bytes, signature: str, secret: str) -> bool:
    """Generic HMAC-SHA256 check. A real gateway adapter must map its own documented scheme onto this; none is verified yet."""
    return bool(secret) and hmac.compare_digest(sign_body(raw, secret), signature or "")
