from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(request):
    return JsonResponse({"status": "ok", "service": "furniture_ecommerce"})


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
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
