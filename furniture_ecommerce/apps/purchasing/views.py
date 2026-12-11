from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrStaff
from apps.purchasing.models import Purchase, Supplier
from apps.purchasing.serializers import PurchaseSerializer, SupplierSerializer
from apps.purchasing.services import receive_purchase_order


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [IsAdminOrStaff]
    search_fields = ["name", "contact_person", "phone", "email"]


class PurchaseViewSet(viewsets.ModelViewSet):
    queryset = Purchase.objects.select_related("supplier").prefetch_related(
        "items__product_variant__product"
    )
    serializer_class = PurchaseSerializer
    permission_classes = [IsAdminOrStaff]
    filterset_fields = ["supplier", "status"]
    search_fields = ["purchase_number", "supplier__name"]

    @action(detail=True, methods=["post"], url_path="receive")
    def receive(self, request, pk=None):
        try:
            purchase = receive_purchase_order(purchase_id=pk, user=request.user)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PurchaseSerializer(purchase).data)
