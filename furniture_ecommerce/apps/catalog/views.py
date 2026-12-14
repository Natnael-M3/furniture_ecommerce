from django.conf import settings
from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrReadOnly, IsSuperuserOrAdmin
from apps.catalog.defaults import ensure_default_categories
from apps.catalog.models import (
    AttributeValue,
    Category,
    Product,
    ProductAttribute,
    ProductImage,
    ProductVariant,
    VariantAttributeValue,
)
from apps.catalog.serializers import (
    AttributeValueSerializer,
    CategorySerializer,
    ProductAttributeSerializer,
    ProductImageSerializer,
    ProductSerializer,
    ProductVariantSerializer,
)


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = None
    search_fields = ["name", "description"]
    filterset_fields = ["parent_category", "is_active"]

    def get_queryset(self):
        qs = Category.objects.prefetch_related("subcategories")
        user = self.request.user
        is_admin = user.is_authenticated and user.is_admin_user
        include_inactive = self.request.query_params.get("include_inactive") == "true"
        explicit_is_active = self.request.query_params.get("is_active")
        if not is_admin:
            qs = qs.filter(is_active=True)
        elif self.action == "list" and not include_inactive and explicit_is_active is None:
            qs = qs.filter(is_active=True)
        if self.request.query_params.get("roots_only") == "true":
            qs = qs.filter(parent_category__isnull=True)
        return qs

    def list(self, request, *args, **kwargs):
        if (
            not getattr(settings, "IS_TESTING", False)
            and getattr(settings, "AUTO_SEED_DEFAULT_CATEGORIES", True)
            and not Category.objects.exists()
        ):
            ensure_default_categories()
        return super().list(request, *args, **kwargs)

    @action(
        detail=False,
        methods=["post"],
        url_path="seed-defaults",
        permission_classes=[IsSuperuserOrAdmin],
    )
    def seed_defaults(self, request):
        created_count, _ = ensure_default_categories()
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response(
            {
                "created_count": created_count,
                "total_categories": queryset.count(),
                "categories": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
        except ProtectedError:
            instance.is_active = False
            instance.save(update_fields=["is_active"])
            return Response(
                {"detail": "Category has linked records and was soft-deactivated."},
                status=status.HTTP_200_OK,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "description", "product_code", "variants__sku"]
    filterset_fields = ["category", "is_active", "is_featured", "sales_type"]
    ordering_fields = ["created_at", "name"]

    def get_permissions(self):
        if self.action in {"update", "partial_update", "destroy"}:
            return [IsSuperuserOrAdmin()]
        return super().get_permissions()

    def get_queryset(self):
        qs = Product.objects.select_related("category").prefetch_related(
            "attributes__values",
            "variants__inventory",
            "variants__attribute_values__attribute_value__attribute",
            "images",
        )
        user = self.request.user
        is_admin = user.is_authenticated and user.is_admin_user
        include_inactive = self.request.query_params.get("include_inactive") == "true"
        explicit_is_active = self.request.query_params.get("is_active")
        if not is_admin:
            qs = qs.filter(is_active=True)
        elif self.action == "list" and not include_inactive and explicit_is_active is None:
            qs = qs.filter(is_active=True)

        min_price = self.request.query_params.get("min_price")
        max_price = self.request.query_params.get("max_price")
        attr_value = self.request.query_params.get("attribute_value")
        in_stock = self.request.query_params.get("in_stock")
        if min_price:
            qs = qs.filter(variants__selling_price__gte=min_price)
        if max_price:
            qs = qs.filter(variants__selling_price__lte=max_price)
        if attr_value:
            qs = qs.filter(variants__attribute_values__attribute_value__value__iexact=attr_value)
        if in_stock == "true":
            qs = qs.filter(variants__inventory__quantity_on_hand__gt=0)
        return qs.distinct()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            with transaction.atomic():
                # Clear join links first so VariantAttributeValue -> AttributeValue (PROTECT)
                # does not block deleting products that have no order/purchase/stock history.
                VariantAttributeValue.objects.filter(variant__product=instance).delete()
                instance.delete()
        except ProtectedError:
            instance.is_active = False
            instance.save(update_fields=["is_active"])
            return Response(
                {"detail": "Product has historical transactions and was soft-deactivated."},
                status=status.HTTP_200_OK,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProductAttributeViewSet(viewsets.ModelViewSet):
    queryset = ProductAttribute.objects.prefetch_related("values").all()
    serializer_class = ProductAttributeSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = None
    filterset_fields = ["product"]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete attribute while one of its values is used by a product variant."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class AttributeValueViewSet(viewsets.ModelViewSet):
    queryset = AttributeValue.objects.select_related("attribute").all()
    serializer_class = AttributeValueSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = None
    filterset_fields = ["attribute", "attribute__product"]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete value while it is used by an existing product variant."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProductVariantViewSet(viewsets.ModelViewSet):
    queryset = ProductVariant.objects.select_related("product", "inventory").prefetch_related(
        "attribute_values__attribute_value__attribute"
    )
    serializer_class = ProductVariantSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ["product", "is_active"]
    search_fields = ["sku", "product__name"]


class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.all()
    serializer_class = ProductImageSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["product", "variant"]
