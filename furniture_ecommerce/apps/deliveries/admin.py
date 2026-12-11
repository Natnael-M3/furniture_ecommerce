from django.contrib import admin

from apps.deliveries.models import Delivery


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ("tracking_reference", "delivery_status", "driver_name", "scheduled_date", "delivered_at")
    list_filter = ("delivery_status",)
    search_fields = ("tracking_reference", "driver_name")
