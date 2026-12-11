from rest_framework import serializers

from apps.manufacturing.models import ManufacturingCost
from apps.manufacturing.services import record_manufacturing_batch


class ManufacturingCostSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source="product_variant.sku", read_only=True)
    product_name = serializers.CharField(source="product_variant.product.name", read_only=True)

    class Meta:
        model = ManufacturingCost
        fields = [
            "id",
            "product_variant",
            "sku",
            "product_name",
            "batch_number",
            "material_cost",
            "labor_cost",
            "other_production_cost",
            "total_production_cost",
            "quantity_produced",
            "unit_production_cost",
            "production_date",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "total_production_cost", "unit_production_cost", "created_at"]

    def create(self, validated_data):
        request = self.context.get("request")
        user = request.user if request and request.user.is_authenticated else None
        return record_manufacturing_batch(
            variant=validated_data["product_variant"],
            batch_number=validated_data["batch_number"],
            material_cost=validated_data["material_cost"],
            labor_cost=validated_data["labor_cost"],
            other_production_cost=validated_data["other_production_cost"],
            quantity_produced=validated_data["quantity_produced"],
            production_date=validated_data["production_date"],
            notes=validated_data.get("notes", ""),
            user=user,
        )
