"""Configurable object storage. Local disk for development; any S3-compatible bucket through configuration.
Public and private objects are kept apart: private objects are never reachable by a public URL."""
import os
import re
from django.conf import settings
KEY_RE = re.compile(r"^([a-z][a-z0-9-]*/[0-9a-f]{32}/(thumb|medium|large)\.webp|documents/[0-9a-f]{32}\.(pdf|jpg|png|webp))$")   # photos, and verification documents (private only)
class StorageError(Exception): pass
def check_key(key):
    if not KEY_RE.match(key or ""): raise StorageError("invalid storage key")
def check_visibility(key, public):
    check_key(key)
    # Verification documents are always private. Reject an accidental public
    # write/read instead of relying only on the bucket policy or URL shape.
    if public and key.startswith("documents/"):
        raise StorageError("verification documents cannot be stored or served publicly")
class LocalStorage:
    name = "local"
    def _path(self, key, public):
        check_visibility(key, public); return (settings.PUBLIC_MEDIA_ROOT if public else settings.PRIVATE_MEDIA_ROOT) / key
    def put(self, key, data, content_type, public):
        p = self._path(key, public); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
    def get(self, key, public):
        try: return self._path(key, public).read_bytes()
        except FileNotFoundError: raise StorageError("object not found")
    def delete(self, key, public): self._path(key, public).unlink(missing_ok=True)
    def public_url(self, key): check_visibility(key, True); return "/media/" + key
    def private_url(self, key, ttl): return None          # the app serves private objects itself, through signed, expiring links
_s3 = None
class S3Storage:
    """Needs `pip install boto3` and the S3_* settings. Public objects live under public/, private ones under private/ (keep that prefix private in the bucket policy)."""
    name = "s3"
    def _client(self):
        global _s3
        if _s3 is None:
            import boto3
            _s3 = boto3.client("s3", endpoint_url=settings.S3_ENDPOINT_URL or None, region_name=settings.S3_REGION or os.environ.get("AWS_DEFAULT_REGION") or None,
                               aws_access_key_id=settings.S3_ACCESS_KEY_ID or None, aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY or None)
        return _s3
    def _k(self, key, public): check_visibility(key, public); return ("public/" if public else "private/") + key
    def put(self, key, data, content_type, public):
        self._client().put_object(Bucket=settings.S3_BUCKET, Key=self._k(key, public), Body=data, ContentType=content_type,
                                  CacheControl="public, max-age=31536000, immutable" if public else "private, no-store")
    def get(self, key, public):
        try: return self._client().get_object(Bucket=settings.S3_BUCKET, Key=self._k(key, public))["Body"].read()
        except Exception as e: raise StorageError(str(e))
    def delete(self, key, public): self._client().delete_object(Bucket=settings.S3_BUCKET, Key=self._k(key, public))
    def public_url(self, key):
        if not settings.S3_PUBLIC_BASE_URL: raise StorageError("S3_PUBLIC_BASE_URL is not set")
        return f"{settings.S3_PUBLIC_BASE_URL.rstrip('/')}/{self._k(key, True)}"
    def private_url(self, key, ttl):
        return self._client().generate_presigned_url("get_object", Params={"Bucket": settings.S3_BUCKET, "Key": self._k(key, False)}, ExpiresIn=ttl)
def get_storage(): return S3Storage() if settings.STORAGE_BACKEND == "s3" else LocalStorage()
