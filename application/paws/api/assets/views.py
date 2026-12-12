from django.http import Http404, HttpResponse
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from django.core import signing
from .models import MediaAsset
from .service import read_variant, unsign
from .storage import StorageError, get_storage
def serve_public(request, key):
    """Public photos only. Private objects have no public route. With S3 the URLs point at the bucket or CDN and this is never used."""
    try: data = get_storage().get(key, True)
    except StorageError: raise Http404()
    r = HttpResponse(data, content_type="image/webp"); r["Cache-Control"] = "public, max-age=31536000, immutable"; r["X-Content-Type-Options"] = "nosniff"; return r
class AssetServe(APIView):
    """The signed token is the permission. It is put only in responses for people allowed to see the image, and it expires quickly."""
    permission_classes, authentication_classes = [AllowAny], []
    def get(self, request, token):
        try:
            aid, variant = unsign(token); a = MediaAsset.objects.get(pk=aid); data = read_variant(a, variant)
        except (signing.BadSignature, MediaAsset.DoesNotExist, StorageError, ValueError): raise Http404()
        r = HttpResponse(data, content_type="image/webp"); r["Cache-Control"] = "private, no-store"; r["X-Content-Type-Options"] = "nosniff"; return r
