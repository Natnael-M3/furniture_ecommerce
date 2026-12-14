import mimetypes
import posixpath

from django.conf import settings
from django.contrib import admin
from django.core.files.storage import default_storage
from django.db import DatabaseError
from django.http import Http404, HttpResponse, JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve


def health_check(request):
    return JsonResponse({"status": "ok", "service": "furniture_ecommerce"})


def serve_media_file(request, path):
    if not getattr(settings, "SERVE_MEDIA", True):
        raise Http404("Media serving is disabled.")

    clean_path = posixpath.normpath((path or "").replace("\\", "/")).lstrip("/")
    if not clean_path or clean_path.startswith("..") or "/../" in clean_path:
        raise Http404("Invalid media path.")

    from apps.catalog.models import StoredMediaFile

    try:
        record = StoredMediaFile.objects.filter(name=clean_path).first()
    except DatabaseError:
        record = None
    if record is not None:
        resp = HttpResponse(bytes(record.content), content_type=record.content_type)
        resp["Cache-Control"] = "public, max-age=604800"
        resp["Access-Control-Allow-Origin"] = "*"
        return resp

    if default_storage.exists(clean_path):
        guessed_type = mimetypes.guess_type(clean_path)[0] or "application/octet-stream"
        with default_storage.open(clean_path, "rb") as fh:
            resp = HttpResponse(fh.read(), content_type=guessed_type)
        resp["Cache-Control"] = "public, max-age=604800"
        resp["Access-Control-Allow-Origin"] = "*"
        return resp

    resp = serve(request, clean_path, document_root=settings.MEDIA_ROOT)
    resp["Access-Control-Allow-Origin"] = "*"
    return resp


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/catalog/", include("apps.catalog.urls")),
    path("api/inventory/", include("apps.inventory.urls")),
    path("api/purchasing/", include("apps.purchasing.urls")),
    path("api/manufacturing/", include("apps.manufacturing.urls")),
    path("api/cart/", include("apps.cart.urls")),
    path("api/orders/", include("apps.orders.urls")),
    path("api/custom-furniture/", include("apps.custom_furniture.urls")),
    path("api/payments/", include("apps.payments.urls")),
    path("api/deliveries/", include("apps.deliveries.urls")),
    path("api/finance/", include("apps.finance.urls")),
    path("api/reviews/", include("apps.reviews.urls")),
]

media_prefix = settings.MEDIA_URL.lstrip("/")
urlpatterns += [
    re_path(rf"^{media_prefix}(?P<path>.*)$", serve_media_file),
]
