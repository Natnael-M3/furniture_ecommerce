from rest_framework import serializers

from apps.deliveries.models import Delivery


class DeliverySerializer(serializers.ModelSerializer):
    ready_made_order_number = serializers.CharField(
        source="ready_made_order.order_number", read_only=True
    )
    custom_order_number = serializers.CharField(
        source="custom_order.order_number", read_only=True
    )

    class Meta:
        model = Delivery
        fields = [
            "id",
            "ready_made_order",
            "ready_made_order_number",
            "custom_order",
            "custom_order_number",
            "delivery_status",
            "tracking_reference",
            "driver_name",
            "driver_phone",
            "scheduled_date",
            "delivered_at",
            "installation_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tracking_reference", "created_at", "updated_at"]
