from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.inventory.views import (
    InventoryViewSet,
    MaterialMovementListView,
    RawMaterialViewSet,
    RestockNotificationCreateView,
    StockMovementListView,
)

router = DefaultRouter()
router.register("stock", InventoryViewSet, basename="inventory-stock")
router.register("materials", RawMaterialViewSet, basename="raw-material")

urlpatterns = [
    path("movements/", StockMovementListView.as_view(), name="stock-movements"),
    path("material-movements/", MaterialMovementListView.as_view(), name="material-movements"),
    path("restock-alerts/", RestockNotificationCreateView.as_view(), name="restock-alerts"),
    path("", include(router.urls)),
]
