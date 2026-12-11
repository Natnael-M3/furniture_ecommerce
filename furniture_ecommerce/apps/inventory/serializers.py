from decimal import Decimal
from rest_framework import serializers

from apps.inventory.models import (
    Inventory,
    MaterialMovement,
    RawMaterial,
    RestockNotification,
    StockMovement,
)


class InventorySerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source="variant.sku", read_only=True)
    product_name = serializers.CharField(source="variant.product.name", read_only=True)
    variant_label = serializers.CharField(source="variant.variant_label", read_only=True)
    quantity_available = serializers.IntegerField(read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    stock_value = serializers.SerializerMethodField()

    class Meta:
        model = Inventory
        fields = [
            "id",
            "variant",
            "sku",
            "product_name",
            "variant_label",
            "quantity_on_hand",
            "quantity_reserved",
            "quantity_available",
            "average_unit_cost",
            "stock_value",
            "reorder_level",
            "is_low_stock",
            "updated_at",
        ]

    def get_stock_value(self, obj):
        return str((Decimal(obj.quantity_on_hand) * obj.average_unit_cost).quantize(Decimal("0.01")))


class StockAdjustmentInputSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField()
    delta = serializers.IntegerField()
    movement_type = serializers.ChoiceField(
        choices=[
            StockMovement.MovementType.ADJUSTMENT,
            StockMovement.MovementType.DAMAGE,
            StockMovement.MovementType.RETURN,
        ],
        default=StockMovement.MovementType.ADJUSTMENT,
    )
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class VariantStockInSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    unit_cost = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.00"))
    movement_type = serializers.ChoiceField(
        choices=[
            StockMovement.MovementType.PURCHASE,
            StockMovement.MovementType.PRODUCTION,
            StockMovement.MovementType.RETURN,
        ],
        default=StockMovement.MovementType.PURCHASE,
    )
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class VariantStockOutSerializer(serializers.Serializer):
    variant_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    movement_type = serializers.ChoiceField(
        choices=[
            StockMovement.MovementType.SALE,
            StockMovement.MovementType.DAMAGE,
            StockMovement.MovementType.ADJUSTMENT,
        ],
        default=StockMovement.MovementType.ADJUSTMENT,
    )
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class StockMovementSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source="variant.sku", read_only=True)
    product_name = serializers.CharField(source="variant.product.name", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "variant",
            "sku",
            "product_name",
            "movement_type",
            "quantity",
            "unit_cost",
            "reference",
            "notes",
            "created_by",
            "created_at",
        ]


class RawMaterialSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    stock_value = serializers.SerializerMethodField()

    class Meta:
        model = RawMaterial
        fields = [
            "id",
            "name",
            "sku",
            "unit",
            "quantity_on_hand",
            "reorder_level",
            "unit_cost",
            "stock_value",
            "supplier",
            "supplier_name",
            "is_active",
            "is_low_stock",
            "updated_at",
        ]

    def get_stock_value(self, obj):
        return str((obj.quantity_on_hand * obj.unit_cost).quantize(Decimal("0.01")))


class MaterialMovementSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    unit = serializers.CharField(source="material.unit", read_only=True)

    class Meta:
        model = MaterialMovement
        fields = [
            "id",
            "material",
            "material_name",
            "unit",
            "movement_type",
            "quantity",
            "unit_cost",
            "reference",
            "notes",
            "created_by",
            "created_at",
        ]


class MaterialStockInSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    unit_cost = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.00"))
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class MaterialStockOutSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    movement_type = serializers.ChoiceField(
        choices=[
            MaterialMovement.MovementType.STOCK_OUT,
            MaterialMovement.MovementType.DAMAGE,
            MaterialMovement.MovementType.ADJUSTMENT,
        ],
        default=MaterialMovement.MovementType.STOCK_OUT,
    )
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class RestockNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = RestockNotification
        fields = ["id", "customer", "email", "variant", "is_notified", "notified_at", "created_at"]
        read_only_fields = ["id", "customer", "is_notified", "notified_at", "created_at"]
