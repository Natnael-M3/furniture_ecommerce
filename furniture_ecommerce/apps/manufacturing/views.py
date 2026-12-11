from rest_framework import viewsets

from apps.accounts.permissions import IsAdminOrStaff
from apps.manufacturing.models import ManufacturingCost
from apps.manufacturing.serializers import ManufacturingCostSerializer


class ManufacturingCostViewSet(viewsets.ModelViewSet):
    queryset = ManufacturingCost.objects.select_related("product_variant__product").all()
    serializer_class = ManufacturingCostSerializer
    permission_classes = [IsAdminOrStaff]
    filterset_fields = ["product_variant"]
    search_fields = ["batch_number", "product_variant__sku"]
