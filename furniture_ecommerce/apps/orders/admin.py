from django.contrib import admin

from apps.orders.models import Order, OrderItem, ReturnRequest


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product_variant",
        "product_name_snapshot",
        "variant_snapshot",
        "quantity",
        "unit_selling_price",
        "unit_cost_snapshot",
        "subtotal",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "total_amount", "payment_status", "order_status", "created_at")
    list_filter = ("order_status", "payment_status")
    search_fields = ("order_number", "customer__email")
    inlines = [OrderItemInline]


admin.site.register(ReturnRequest)
