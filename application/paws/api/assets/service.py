"""Everything about media goes through here: upload, publish after review, replace, delete, serve."""
from django.core import signing
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from core.models import audit
from orders.services import OrderError
from .imaging import process_image
from .models import MediaAsset
from .storage import StorageError, get_storage
K = MediaAsset.Kind; S = MediaAsset.Status
PUBLIC_KINDS = {K.SHELTER_PROFILE, K.SHELTER_COVER, K.FOOD_PHOTO, K.PROVIDER_PROFILE}
OWNER_FIELD = {K.SHELTER_PROFILE: "shelter", K.SHELTER_COVER: "shelter", K.FOOD_PHOTO: "listing", K.PROVIDER_PROFILE: "provider"}
SALT = "paws-asset-v1"
def _slug(kind): return kind.lower().replace("_", "-")
def _slot(kind, owner): return MediaAsset.objects.filter(kind=kind, **{OWNER_FIELD[kind]: owner})
def _write(asset, variants):
    st = get_storage(); keys = {}
    for name, data in variants.items():
        keys[name] = f"{_slug(asset.kind)}/{asset.id.hex}/{name}.webp"; st.put(keys[name], data, "image/webp", asset.public)
    asset.variants = keys
def _delete_files(asset):
    st = get_storage()
    for key in asset.variants.values():
        try: st.delete(key, asset.public)
        except Exception: pass
def _retire(asset, status, note=""):
    _delete_files(asset); asset.variants = {}; asset.public = False; asset.status = status; asset.moderation_note = note[:300]; asset.save()
def upload_public(kind, upload, user, owner):
    """Stored privately and marked PENDING. It goes public only when a staff member approves it."""
    if kind not in PUBLIC_KINDS: raise OrderError("bad_kind", "That kind of photo is not supported")
    variants, (w, h), digest = process_image(upload)
    with transaction.atomic():
        for old in _slot(kind, owner).filter(status=S.PENDING): _retire(old, S.REMOVED, "replaced before review")
        a = MediaAsset(kind=kind, status=S.PENDING, public=False, width=w, height=h, sha256=digest, uploaded_by=user, **{OWNER_FIELD[kind]: owner})
        _write(a, variants); a.save()
    audit(f"user:{user.id}", "media.upload", f"asset:{a.id}", kind=kind)
    from notifications.services import notify_staff
    notify_staff("media", "Photo waiting for review", f"A {kind.lower().replace('_', ' ')} was uploaded.", "/admin/media", f"media:{a.id}")
    return a
def prepare_uploads(uploads, limit=3):
    """Validate and re-encode every photo first, so a bad file never leaves earlier ones half stored."""
    if len(uploads) > limit: raise OrderError("too_many_files", f"At most {limit} photos at a time")
    return [process_image(u) for u in uploads]
def upload_private(kind, upload, user, processed=None, **owner):
    """Evidence and dispute attachments: never public, visible only through signed, expiring links to people allowed to see them."""
    variants, (w, h), digest = processed or process_image(upload)
    a = MediaAsset(kind=kind, status=S.APPROVED, public=False, width=w, height=h, sha256=digest, uploaded_by=user, **owner); _write(a, variants); a.save(); return a
def approve(asset, staff):
    if asset.status != S.PENDING or asset.kind not in PUBLIC_KINDS: raise OrderError("not_pending", "Only a photo waiting for review can be approved")
    st = get_storage(); owner = getattr(asset, OWNER_FIELD[asset.kind])
    with transaction.atomic():
        for old in _slot(asset.kind, owner).filter(status=S.APPROVED).exclude(pk=asset.pk): _retire(old, S.REMOVED, "replaced by a newer photo")
        for key in asset.variants.values():                       # publish: copy from private to public storage, then delete the private copy
            st.put(key, st.get(key, False), "image/webp", True); st.delete(key, False)
        asset.public, asset.status, asset.moderated_by, asset.moderated_at, asset.moderation_note = True, S.APPROVED, staff, timezone.now(), ""; asset.save()
    audit(f"staff:{staff.id}", "media.approve", f"asset:{asset.id}", kind=asset.kind); _tell_uploader(asset, "Photo approved", "Your photo is now visible to supporters.")
def reject(asset, staff, note):
    if asset.status != S.PENDING: raise OrderError("not_pending", "Only a photo waiting for review can be rejected")
    if not (note or "").strip(): raise OrderError("notes_required", "Tell the uploader why the photo was not accepted")
    _retire(asset, S.REJECTED, note); asset.moderated_by, asset.moderated_at = staff, timezone.now(); asset.save()
    audit(f"staff:{staff.id}", "media.reject", f"asset:{asset.id}", kind=asset.kind); _tell_uploader(asset, "Photo not accepted", note.strip())
def remove(asset, staff, note=""):
    if asset.status in (S.REMOVED, S.REJECTED): raise OrderError("already_gone", "That photo is already gone")
    _retire(asset, S.REMOVED, note or "removed by staff"); asset.moderated_by, asset.moderated_at = staff, timezone.now(); asset.save()
    audit(f"staff:{staff.id}", "media.remove", f"asset:{asset.id}", kind=asset.kind); _tell_uploader(asset, "Photo removed", note.strip() or "A SecondBowl admin removed this photo.")
def delete_slot(kind, owner, user):
    n = 0
    for a in _slot(kind, owner).filter(status__in=[S.PENDING, S.APPROVED]): _retire(a, S.REMOVED, "deleted by owner"); n += 1
    if n: audit(f"user:{user.id}", "media.delete", f"{OWNER_FIELD[kind]}:{getattr(owner, 'slug', None) or owner.pk}", kind=kind)
    return n
def _tell_uploader(asset, title, body):
    if asset.uploaded_by_id:
        from notifications.services import notify
        notify(asset.uploaded_by, "media", title, body, "", f"media:{asset.id}:{asset.status}")
def live(kind, owner): return _slot(kind, owner).filter(status=S.APPROVED).order_by("-created_at").first()
def latest(kind, owner): return _slot(kind, owner).exclude(status=S.REMOVED).order_by("-created_at").first()
def public_urls(asset):
    if not asset or not asset.public: return None
    st = get_storage(); u = {n: st.public_url(k) for n, k in asset.variants.items()}
    return {"urls": u, "src": u["medium"], "srcset": f"{u['thumb']} 320w, {u['medium']} 800w, {u['large']} 1280w", "width": asset.width, "height": asset.height}
def live_view(kind, owner): return public_urls(live(kind, owner))
def owner_view(kind, owner):
    """What the uploader sees: the published photo, plus any photo still waiting or turned down (with the reason)."""
    a = latest(kind, owner)
    return {"live": live_view(kind, owner), "status": a.status if a else None, "note": a.moderation_note if a and a.status == S.REJECTED else "",
            "pending": private_urls(a) if a and a.status == S.PENDING else None}
# ---- private objects: signed, expiring links
def sign(asset_id, variant): return signing.dumps({"a": str(asset_id), "v": variant}, salt=SALT)
def unsign(token):
    d = signing.loads(token, salt=SALT, max_age=settings.EVIDENCE_URL_TTL_SECONDS); return d["a"], d["v"]
def private_urls(asset):
    if not asset or not asset.variants: return None
    st = get_storage(); out = {}
    for v in ("thumb", "large"):
        ext = st.private_url(asset.variants[v], settings.S3_PRIVATE_URL_TTL) if not asset.public else None
        out[v] = ext or f"/api/v1/assets/{sign(asset.id, v)}/"
    return {"thumb": out["thumb"], "url": out["large"]}
def read_variant(asset, variant):
    key = asset.variants.get(variant) or asset.variants.get("large")
    if not key: raise StorageError("no such image")
    return get_storage().get(key, asset.public)
