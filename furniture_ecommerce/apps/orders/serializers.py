from decimal import Decimal
from rest_framework import serializers

from apps.orders.models import Order, OrderItem, ReturnRequest


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product_variant",
            "product_name_snapshot",
            "variant_snapshot",
            "quantity",
            "unit_selling_price",
            "unit_cost_snapshot",
            "subtotal",
        ]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_email = serializers.EmailField(source="customer.email", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "customer",
            "customer_email",
            "subtotal",
            "discount",
            "delivery_fee",
            "total_amount",
            "payment_status",
            "order_status",
            "delivery_address_snapshot",
            "notes",
            "items",
            "created_at",
            "updated_at",
        ]


class CheckoutInputSerializer(serializers.Serializer):
    address_id = serializers.IntegerField(required=False)
    delivery_address = serializers.DictField(required=False)
    delivery_fee = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, default=Decimal("0.00")
    )
    discount = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, default=Decimal("0.00")
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ReturnRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReturnRequest
        fields = [
            "id",
            "order_item",
            "customer",
            "quantity",
            "reason",
            "status",
            "refund_amount",
            "admin_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "customer", "status", "refund_amount", "admin_notes", "created_at", "updated_at"]
