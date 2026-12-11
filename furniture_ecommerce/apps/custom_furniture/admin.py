from django.contrib import admin

from apps.custom_furniture.models import (
    CustomDesign,
    CustomDesignImage,
    CustomFurnitureRequest,
    CustomOrder,
    CustomRequestImage,
    DesignArt,
    DesignArtBooking,
    Quotation,
)


@admin.register(CustomDesign)
class CustomDesignAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "is_active", "created_at")
    list_filter = ("category", "is_active")


@admin.register(CustomFurnitureRequest)
class CustomFurnitureRequestAdmin(admin.ModelAdmin):
    list_display = ("request_number", "customer", "furniture_type", "quantity", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("request_number", "customer__email", "contact_phone")


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ("quotation_number", "request", "total_amount", "deposit_amount", "status", "valid_until")
    list_filter = ("status",)


@admin.register(CustomOrder)
class CustomOrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "total_amount", "deposit_paid", "balance_due", "production_status")
    list_filter = ("production_status", "delivery_status")


admin.site.register(CustomDesignImage)
admin.site.register(CustomRequestImage)
admin.site.register(DesignArt)
admin.site.register(DesignArtBooking)
