from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.custom_furniture.views import (
    CustomDesignViewSet,
    CustomFurnitureRequestViewSet,
    CustomOrderViewSet,
    DesignArtBookingViewSet,
    DesignArtViewSet,
    QuotationViewSet,
)

router = DefaultRouter()
router.register("designs", CustomDesignViewSet, basename="custom-design")
router.register("requests", CustomFurnitureRequestViewSet, basename="custom-request")
router.register("quotations", QuotationViewSet, basename="quotation")
router.register("orders", CustomOrderViewSet, basename="custom-order")
router.register("arts", DesignArtViewSet, basename="design-art")
router.register("art-bookings", DesignArtBookingViewSet, basename="design-art-booking")

urlpatterns = [
    path("", include(router.urls)),
]
