from django.contrib import admin

from apps.manufacturing.models import ManufacturingCost


@admin.register(ManufacturingCost)
class ManufacturingCostAdmin(admin.ModelAdmin):
    list_display = (
        "batch_number",
        "product_variant",
        "quantity_produced",
        "total_production_cost",
        "unit_production_cost",
        "production_date",
    )
    search_fields = ("batch_number", "product_variant__sku")
