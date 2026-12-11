from decimal import Decimal
from rest_framework import serializers

from apps.cart.models import Cart, CartItem
from apps.inventory.models import Inventory


class CartItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source="product_variant.product_id", read_only=True)
    product_name = serializers.CharField(source="product_variant.product.name", read_only=True)
    sku = serializers.CharField(source="product_variant.sku", read_only=True)
    variant_label = serializers.CharField(source="product_variant.variant_label", read_only=True)
    unit_price = serializers.DecimalField(
        source="product_variant.selling_price", max_digits=14, decimal_places=2, read_only=True
    )
    available_stock = serializers.SerializerMethodField()
    line_subtotal = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id",
            "product_variant",
            "product_id",
            "product_name",
            "sku",
            "variant_label",
            "unit_price",
            "quantity",
            "available_stock",
            "line_subtotal",
            "added_at",
        ]
        read_only_fields = ["id", "added_at"]

    def get_available_stock(self, obj):
        try:
            return obj.product_variant.inventory.quantity_available
        except Inventory.DoesNotExist:
            return 0

    def get_line_subtotal(self, obj):
        return str((obj.product_variant.selling_price * Decimal(obj.quantity)).quantize(Decimal("0.01")))


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["id", "customer", "items", "subtotal", "updated_at"]

    def get_subtotal(self, obj):
        total = sum(
            (item.product_variant.selling_price * Decimal(item.quantity) for item in obj.items.all()),
            Decimal("0.00"),
        )
        return str(total.quantize(Decimal("0.01")))
