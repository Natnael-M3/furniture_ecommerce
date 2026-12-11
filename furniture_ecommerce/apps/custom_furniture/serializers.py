import uuid
from rest_framework import serializers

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


class CustomDesignImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomDesignImage
        fields = ["id", "design", "image", "display_order"]


class CustomDesignSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    images = CustomDesignImageSerializer(many=True, read_only=True)

    class Meta:
        model = CustomDesign
        fields = [
            "id",
            "name",
            "category",
            "category_name",
            "description",
            "cover_image",
            "reference_url",
            "is_active",
            "images",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class CustomRequestImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomRequestImage
        fields = ["id", "request", "image", "uploaded_at"]
        read_only_fields = ["id", "uploaded_at"]


class QuotationSerializer(serializers.ModelSerializer):
    request_number = serializers.CharField(source="request.request_number", read_only=True)

    class Meta:
        model = Quotation
        fields = [
            "id",
            "request",
            "request_number",
            "quotation_number",
            "material_cost",
            "labor_cost",
            "other_cost",
            "delivery_cost",
            "total_amount",
            "deposit_amount",
            "balance_amount",
            "valid_until",
            "status",
            "admin_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "quotation_number", "balance_amount", "created_at", "updated_at"]

    def create(self, validated_data):
        validated_data["quotation_number"] = f"QTN-{uuid.uuid4().hex[:8].upper()}"
        return super().create(validated_data)


class CustomFurnitureRequestSerializer(serializers.ModelSerializer):
    images = CustomRequestImageSerializer(many=True, read_only=True)
    quotations = QuotationSerializer(many=True, read_only=True)
    selected_design_name = serializers.CharField(
        source="selected_design.name", read_only=True
    )
    furniture_type_name = serializers.CharField(
        source="furniture_type.name", read_only=True
    )
    customer_email = serializers.EmailField(source="customer.email", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)

    class Meta:
        model = CustomFurnitureRequest
        fields = [
            "id",
            "request_number",
            "customer",
            "customer_email",
            "customer_name",
            "selected_design",
            "selected_design_name",
            "furniture_type",
            "furniture_type_name",
            "description",
            "preferred_material",
            "preferred_color",
            "width",
            "height",
            "depth",
            "quantity",
            "customer_reference_url",
            "contact_phone",
            "preferred_contact_method",
            "status",
            "admin_notes",
            "images",
            "quotations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "request_number",
            "customer",
            "status",
            "admin_notes",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["customer"] = request.user
        validated_data["request_number"] = f"REQ-{uuid.uuid4().hex[:8].upper()}"
        return super().create(validated_data)


class CustomOrderSerializer(serializers.ModelSerializer):
    customer_email = serializers.EmailField(source="customer.email", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    request_number = serializers.CharField(source="request.request_number", read_only=True)
    request_description = serializers.CharField(source="request.description", read_only=True)
    preferred_material = serializers.CharField(source="request.preferred_material", read_only=True)
    preferred_color = serializers.CharField(source="request.preferred_color", read_only=True)
    width = serializers.DecimalField(source="request.width", max_digits=10, decimal_places=2, read_only=True)
    height = serializers.DecimalField(source="request.height", max_digits=10, decimal_places=2, read_only=True)
    depth = serializers.DecimalField(source="request.depth", max_digits=10, decimal_places=2, read_only=True)
    quantity = serializers.IntegerField(source="request.quantity", read_only=True)
    quotation_number = serializers.CharField(
        source="accepted_quotation.quotation_number", read_only=True
    )
    delivery_tracking_reference = serializers.SerializerMethodField()

    class Meta:
        model = CustomOrder
        fields = [
            "id",
            "order_number",
            "customer",
            "customer_email",
            "customer_name",
            "request",
            "request_number",
            "request_description",
            "preferred_material",
            "preferred_color",
            "width",
            "height",
            "depth",
            "quantity",
            "accepted_quotation",
            "quotation_number",
            "total_amount",
            "deposit_required",
            "deposit_paid",
            "balance_due",
            "production_status",
            "delivery_status",
            "delivery_tracking_reference",
            "delivery_address_snapshot",
            "created_at",
            "updated_at",
        ]

    def get_delivery_tracking_reference(self, obj):
        delivery = getattr(obj, "delivery", None)
        return delivery.tracking_reference if delivery else None


class DesignArtSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = DesignArt
        fields = [
            "id",
            "title",
            "origin_country",
            "category",
            "category_name",
            "description",
            "image",
            "estimated_price",
            "lead_time_days",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class DesignArtBookingSerializer(serializers.ModelSerializer):
    art_title = serializers.CharField(source="design_art.title", read_only=True)
    origin_country = serializers.CharField(source="design_art.origin_country", read_only=True)
    art_image = serializers.ImageField(source="design_art.image", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    customer_email = serializers.EmailField(source="customer.email", read_only=True)

    class Meta:
        model = DesignArtBooking
        fields = [
            "id",
            "booking_number",
            "design_art",
            "art_title",
            "origin_country",
            "art_image",
            "customer",
            "customer_name",
            "customer_email",
            "contact_phone",
            "preferred_color",
            "preferred_material",
            "dimensions_notes",
            "quantity",
            "notes",
            "agreed_price",
            "status",
            "admin_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "booking_number",
            "customer",
            "agreed_price",
            "status",
            "admin_notes",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["customer"] = request.user
        validated_data["booking_number"] = f"ART-{uuid.uuid4().hex[:8].upper()}"
        return super().create(validated_data)
