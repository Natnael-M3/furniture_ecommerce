from decimal import Decimal
from django.db import transaction
from rest_framework import serializers

from apps.catalog.models import (
    AttributeValue,
    Category,
    Product,
    ProductAttribute,
    ProductImage,
    ProductVariant,
    VariantAttributeValue,
)
from apps.inventory.models import Inventory, StockMovement
from apps.inventory.services import receive_stock_with_weighted_avg


class CategorySerializer(serializers.ModelSerializer):
    subcategories = serializers.SerializerMethodField()
    parent_name = serializers.CharField(source="parent_category.name", read_only=True)
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "description",
            "parent_category",
            "parent_name",
            "display_name",
            "image",
            "slug",
            "is_active",
            "created_at",
            "subcategories",
        ]
        read_only_fields = ["id", "created_at", "subcategories", "parent_name", "display_name"]
        validators = []
        extra_kwargs = {
            "slug": {"required": False, "allow_blank": True, "validators": []},
        }

    def get_display_name(self, obj):
        return str(obj)

    def validate(self, attrs):
        name = (attrs.get("name") or getattr(self.instance, "name", "")).strip()
        parent = attrs.get("parent_category", getattr(self.instance, "parent_category", None))
        if self.instance and parent and parent.id == self.instance.id:
            raise serializers.ValidationError(
                {"parent_category": ["A category cannot be its own parent."]}
            )
        if parent and parent.name.strip().lower() == name.lower():
            raise serializers.ValidationError(
                {"name": ["A furniture type cannot have the same name as its parent category."]}
            )
        qs = Category.objects.filter(parent_category=parent, name__iexact=name)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            label = f"{parent.name} : {name}" if parent else name
            raise serializers.ValidationError(
                {
                    "name": [
                        f'"{label}" already exists. Choose a new name or select it in Post Ready-Made Product.'
                    ]
                }
            )
        if not attrs.get("slug"):
            attrs.pop("slug", None)
        return attrs

    def get_subcategories(self, obj):
        children = obj.subcategories.filter(is_active=True)
        return CategorySerializer(children, many=True, context=self.context).data


class AttributeValueSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source="attribute.name", read_only=True)

    class Meta:
        model = AttributeValue
        fields = ["id", "attribute", "attribute_name", "value"]


class ProductAttributeSerializer(serializers.ModelSerializer):
    values = AttributeValueSerializer(many=True, read_only=True)

    class Meta:
        model = ProductAttribute
        fields = ["id", "product", "name", "is_required", "values"]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "product", "variant", "image", "is_primary", "display_order"]

    def validate(self, attrs):
        product = attrs.get("product") or getattr(self.instance, "product", None)
        variant = attrs.get("variant", getattr(self.instance, "variant", None))
        if not self.instance and product and variant is None:
            existing_count = product.images.filter(variant__isnull=True).count()
            if existing_count >= 5:
                raise serializers.ValidationError(
                    {"image": ["A product can have at most 5 gallery images."]}
                )
        return attrs


class VariantAttributeDetailSerializer(serializers.ModelSerializer):
    attribute_id = serializers.IntegerField(source="attribute_value.attribute_id", read_only=True)
    attribute_name = serializers.CharField(source="attribute_value.attribute.name", read_only=True)
    value_id = serializers.IntegerField(source="attribute_value_id", read_only=True)
    value = serializers.CharField(source="attribute_value.value", read_only=True)

    class Meta:
        model = VariantAttributeValue
        fields = ["attribute_id", "attribute_name", "value_id", "value"]


class ProductVariantSerializer(serializers.ModelSerializer):
    attribute_details = VariantAttributeDetailSerializer(
        source="attribute_values", many=True, read_only=True
    )
    attribute_value_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )
    initial_stock = serializers.IntegerField(write_only=True, required=False, min_value=0, default=0)
    initial_unit_cost = serializers.DecimalField(
        max_digits=14, decimal_places=2, write_only=True, required=False, min_value=Decimal("0.00"), default=Decimal("0.00")
    )
    variant_label = serializers.CharField(read_only=True)
    available_stock = serializers.SerializerMethodField()
    quantity_on_hand = serializers.SerializerMethodField()
    quantity_reserved = serializers.SerializerMethodField()
    is_in_stock = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "product",
            "sku",
            "selling_price",
            "width",
            "height",
            "depth",
            "is_active",
            "variant_label",
            "attribute_details",
            "attribute_value_ids",
            "initial_stock",
            "initial_unit_cost",
            "available_stock",
            "quantity_on_hand",
            "quantity_reserved",
            "is_in_stock",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def _get_inventory(self, obj):
        try:
            return obj.inventory
        except Inventory.DoesNotExist:
            return None

    def get_available_stock(self, obj):
        inv = self._get_inventory(obj)
        return inv.quantity_available if inv else 0

    def get_quantity_on_hand(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.is_admin_user:
            inv = self._get_inventory(obj)
            return inv.quantity_on_hand if inv else 0
        return None

    def get_quantity_reserved(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.is_admin_user:
            inv = self._get_inventory(obj)
            return inv.quantity_reserved if inv else 0
        return None

    def get_is_in_stock(self, obj):
        return self.get_available_stock(obj) > 0

    def validate(self, attrs):
        product = attrs.get("product") or getattr(self.instance, "product", None)
        value_ids = attrs.get("attribute_value_ids")
        if product and value_ids:
            target_set = sorted(set(value_ids))
            if len(target_set) != len(value_ids):
                raise serializers.ValidationError("Duplicate attribute values selected for variant.")
            valid_count = AttributeValue.objects.filter(
                id__in=target_set, attribute__product=product
            ).count()
            if valid_count != len(target_set):
                raise serializers.ValidationError(
                    "All attribute values must belong to the selected product."
                )
            existing_qs = ProductVariant.objects.filter(product=product)
            if self.instance:
                existing_qs = existing_qs.exclude(pk=self.instance.pk)
            for existing in existing_qs.prefetch_related("attribute_values"):
                existing_ids = sorted(
                    existing.attribute_values.values_list("attribute_value_id", flat=True)
                )
                if existing_ids == target_set:
                    raise serializers.ValidationError(
                        "A variant with this exact attribute combination already exists for this product."
                    )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        value_ids = validated_data.pop("attribute_value_ids", [])
        initial_stock = validated_data.pop("initial_stock", 0)
        initial_unit_cost = validated_data.pop("initial_unit_cost", Decimal("0.00"))
        variant = ProductVariant.objects.create(**validated_data)
        Inventory.objects.get_or_create(variant=variant)
        for val_id in value_ids:
            VariantAttributeValue.objects.create(variant=variant, attribute_value_id=val_id)
        if initial_stock > 0:
            request = self.context.get("request")
            user = request.user if request and request.user.is_authenticated else None
            receive_stock_with_weighted_avg(
                variant_id=variant.id,
                quantity=initial_stock,
                unit_cost=initial_unit_cost,
                movement_type=StockMovement.MovementType.PRODUCTION,
                reference=f"INIT-{variant.sku}",
                notes="Initial variant stock on creation",
                user=user,
            )
            variant.refresh_from_db()
        return variant

    def update(self, instance, validated_data):
        value_ids = validated_data.pop("attribute_value_ids", None)
        variant = super().update(instance, validated_data)
        if value_ids is not None:
            instance.attribute_values.all().delete()
            for val_id in value_ids:
                VariantAttributeValue.objects.create(variant=instance, attribute_value_id=val_id)
        return variant


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    attributes = ProductAttributeSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    min_price = serializers.SerializerMethodField()
    total_available_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "category",
            "category_name",
            "description",
            "slug",
            "product_code",
            "sales_type",
            "is_active",
            "is_featured",
            "min_price",
            "total_available_stock",
            "attributes",
            "variants",
            "images",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            "slug": {"required": False, "allow_blank": True, "validators": []},
        }

    def get_min_price(self, obj):
        active_variants = [v for v in obj.variants.all() if v.is_active]
        if not active_variants:
            return None
        return str(min(v.selling_price for v in active_variants))

    def get_total_available_stock(self, obj):
        total = 0
        for v in obj.variants.all():
            if not v.is_active:
                continue
            try:
                total += v.inventory.quantity_available
            except Inventory.DoesNotExist:
                pass
        return total
