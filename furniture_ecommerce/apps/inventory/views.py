from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrStaff
from apps.inventory.models import (
    Inventory,
    MaterialMovement,
    RawMaterial,
    RestockNotification,
    StockMovement,
)
from apps.inventory.serializers import (
    InventorySerializer,
    MaterialMovementSerializer,
    MaterialStockInSerializer,
    MaterialStockOutSerializer,
    RawMaterialSerializer,
    RestockNotificationSerializer,
    StockAdjustmentInputSerializer,
    StockMovementSerializer,
    VariantStockInSerializer,
    VariantStockOutSerializer,
)
from apps.inventory.services import (
    adjust_stock,
    material_stock_in,
    material_stock_out,
    receive_stock_with_weighted_avg,
)


class InventoryViewSet(viewsets.ModelViewSet):
    queryset = Inventory.objects.select_related("variant__product").order_by("id")
    serializer_class = InventorySerializer
    permission_classes = [IsAdminOrStaff]
    search_fields = ["variant__sku", "variant__product__name"]

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        inventories = list(self.get_queryset())
        materials = list(RawMaterial.objects.filter(is_active=True))
        finished_units = sum(i.quantity_on_hand for i in inventories)
        reserved_units = sum(i.quantity_reserved for i in inventories)
        finished_value = sum(
            (Decimal(i.quantity_on_hand) * i.average_unit_cost for i in inventories),
            Decimal("0.00"),
        )
        materials_value = sum(
            (m.quantity_on_hand * m.unit_cost for m in materials),
            Decimal("0.00"),
        )
        low_finished = sum(1 for i in inventories if i.is_low_stock)
        low_materials = sum(1 for m in materials if m.is_low_stock)
        return Response(
            {
                "finished_units_on_hand": finished_units,
                "finished_units_reserved": reserved_units,
                "finished_stock_value": str(finished_value.quantize(Decimal("0.01"))),
                "raw_material_count": len(materials),
                "raw_materials_value": str(materials_value.quantize(Decimal("0.01"))),
                "low_stock_variants": low_finished,
                "low_stock_materials": low_materials,
            }
        )

    @action(detail=False, methods=["get"], url_path="low-stock")
    def low_stock(self, request):
        low = [inv for inv in self.get_queryset() if inv.is_low_stock]
        return Response(InventorySerializer(low, many=True).data)

    @action(detail=False, methods=["post"], url_path="stock-in")
    def stock_in(self, request):
        serializer = VariantStockInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            inv = receive_stock_with_weighted_avg(
                variant_id=d["variant_id"],
                quantity=d["quantity"],
                unit_cost=d["unit_cost"],
                movement_type=d["movement_type"],
                reference=d["reference"],
                notes=d["notes"],
                user=request.user,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(InventorySerializer(inv).data)

    @action(detail=False, methods=["post"], url_path="stock-out")
    def stock_out(self, request):
        serializer = VariantStockOutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            inv = adjust_stock(
                variant_id=d["variant_id"],
                delta=-d["quantity"],
                movement_type=d["movement_type"],
                reference=d["reference"],
                notes=d["notes"],
                user=request.user,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(InventorySerializer(inv).data)

    @action(detail=False, methods=["post"], url_path="adjust")
    def adjust(self, request):
        serializer = StockAdjustmentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            inv = adjust_stock(
                variant_id=data["variant_id"],
                delta=data["delta"],
                movement_type=data["movement_type"],
                reference=data["reference"],
                notes=data["notes"],
                user=request.user,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(InventorySerializer(inv).data)


class RawMaterialViewSet(viewsets.ModelViewSet):
    queryset = RawMaterial.objects.select_related("supplier").order_by("name")
    serializer_class = RawMaterialSerializer
    permission_classes = [IsAdminOrStaff]
    search_fields = ["name", "sku"]
    filterset_fields = ["unit", "is_active"]

    @action(detail=True, methods=["post"], url_path="stock-in")
    def stock_in(self, request, pk=None):
        serializer = MaterialStockInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            material = material_stock_in(
                material_id=pk,
                quantity=d["quantity"],
                unit_cost=d["unit_cost"],
                reference=d["reference"],
                notes=d["notes"],
                user=request.user,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(RawMaterialSerializer(material).data)

    @action(detail=True, methods=["post"], url_path="stock-out")
    def stock_out(self, request, pk=None):
        serializer = MaterialStockOutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            material = material_stock_out(
                material_id=pk,
                quantity=d["quantity"],
                movement_type=d["movement_type"],
                reference=d["reference"],
                notes=d["notes"],
                user=request.user,
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(RawMaterialSerializer(material).data)


class MaterialMovementListView(generics.ListAPIView):
    queryset = MaterialMovement.objects.select_related("material").all()
    serializer_class = MaterialMovementSerializer
    permission_classes = [IsAdminOrStaff]
    filterset_fields = ["material", "movement_type"]
    search_fields = ["reference", "material__name", "material__sku"]


class StockMovementListView(generics.ListAPIView):
    queryset = StockMovement.objects.select_related("variant__product").all()
    serializer_class = StockMovementSerializer
    permission_classes = [IsAdminOrStaff]
    filterset_fields = ["variant", "movement_type"]
    search_fields = ["reference", "variant__sku"]


class RestockNotificationCreateView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RestockNotificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        customer = request.user if request.user.is_authenticated else None
        email = serializer.validated_data["email"]
        variant = serializer.validated_data["variant"]
        obj, created = RestockNotification.objects.get_or_create(
            variant=variant,
            email=email,
            is_notified=False,
            defaults={"customer": customer},
        )
        return Response(
            RestockNotificationSerializer(obj).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
