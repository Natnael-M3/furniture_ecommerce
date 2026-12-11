from decimal import Decimal
from rest_framework import serializers

from apps.purchasing.models import Purchase, PurchaseItem, Supplier


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ["id", "name", "contact_person", "phone", "address", "email", "is_active", "created_at"]


class PurchaseItemSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source="product_variant.sku", read_only=True)
    product_name = serializers.CharField(source="product_variant.product.name", read_only=True)

    class Meta:
        model = PurchaseItem
        fields = ["id", "product_variant", "sku", "product_name", "quantity", "unit_cost", "total_cost"]
        read_only_fields = ["id", "total_cost"]


class PurchaseSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(many=True)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)

    class Meta:
        model = Purchase
        fields = [
            "id",
            "supplier",
            "supplier_name",
            "purchase_number",
            "purchase_date",
            "total_amount",
            "status",
            "notes",
            "received_at",
            "created_at",
            "items",
        ]
        read_only_fields = ["id", "total_amount", "received_at", "created_at"]

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        request = self.context.get("request")
        user = request.user if request and request.user.is_authenticated else None
        purchase = Purchase.objects.create(created_by=user, **validated_data)
        total = Decimal("0.00")
        for item_data in items_data:
            item = PurchaseItem.objects.create(purchase=purchase, **item_data)
            total += item.total_cost
        purchase.total_amount = total.quantize(Decimal("0.01"))
        purchase.save(update_fields=["total_amount"])
        return purchase
