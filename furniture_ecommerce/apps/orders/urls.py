from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.orders.views import CheckoutView, OrderViewSet, ReturnRequestViewSet

router = DefaultRouter()
router.register("list", OrderViewSet, basename="order")
router.register("returns", ReturnRequestViewSet, basename="return-request")

urlpatterns = [
    path("checkout/", CheckoutView.as_view(), name="order-checkout"),
    path("", include(router.urls)),
]
