from django.contrib import admin

from apps.inventory.models import (
    Inventory,
    MaterialMovement,
    RawMaterial,
    RestockNotification,
    StockMovement,
)


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ("variant", "quantity_on_hand", "quantity_reserved", "average_unit_cost", "reorder_level")
    search_fields = ("variant__sku", "variant__product__name")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("variant", "movement_type", "quantity", "unit_cost", "reference", "created_at")
    list_filter = ("movement_type",)
    search_fields = ("variant__sku", "reference")


@admin.register(RawMaterial)
class RawMaterialAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "quantity_on_hand", "unit", "unit_cost", "reorder_level")
    search_fields = ("name", "sku")


admin.site.register(MaterialMovement)
admin.site.register(RestockNotification)
