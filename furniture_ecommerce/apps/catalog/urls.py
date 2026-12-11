from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.catalog.views import (
    AttributeValueViewSet,
    CategoryViewSet,
    ProductAttributeViewSet,
    ProductImageViewSet,
    ProductVariantViewSet,
    ProductViewSet,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")
router.register("attributes", ProductAttributeViewSet, basename="product-attribute")
router.register("attribute-values", AttributeValueViewSet, basename="attribute-value")
router.register("variants", ProductVariantViewSet, basename="product-variant")
router.register("images", ProductImageViewSet, basename="product-image")

urlpatterns = [
    path("", include(router.urls)),
]
