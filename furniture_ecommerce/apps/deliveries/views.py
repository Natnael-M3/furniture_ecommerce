from django.db.models import Q
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrStaff
from apps.deliveries.models import Delivery
from apps.deliveries.serializers import DeliverySerializer


class DeliveryViewSet(viewsets.ModelViewSet):
    serializer_class = DeliverySerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["delivery_status"]
    search_fields = ["tracking_reference", "driver_name"]

    def get_queryset(self):
        qs = Delivery.objects.select_related("ready_made_order", "custom_order")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(
            Q(ready_made_order__customer=self.request.user)
            | Q(custom_order__customer=self.request.user)
        )

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy", "update_status"}:
            return [IsAdminOrStaff()]
        return super().get_permissions()

    @action(detail=True, methods=["patch"], url_path="status", permission_classes=[IsAdminOrStaff])
    def update_status(self, request, pk=None):
        delivery = self.get_object()
        new_status = request.data.get("delivery_status")
        if new_status not in Delivery.Status.values:
            return Response({"detail": "Invalid delivery status."}, status=status.HTTP_400_BAD_REQUEST)
        delivery.delivery_status = new_status
        if new_status == Delivery.Status.DELIVERED and not delivery.delivered_at:
            delivery.delivered_at = timezone.now()
            if delivery.ready_made_order:
                delivery.ready_made_order.order_status = "DELIVERED"
                delivery.ready_made_order.save(update_fields=["order_status", "updated_at"])
            elif delivery.custom_order:
                delivery.custom_order.delivery_status = "DELIVERED"
                delivery.custom_order.production_status = "DELIVERED"
                delivery.custom_order.save(
                    update_fields=["delivery_status", "production_status", "updated_at"]
                )
        for field in ("driver_name", "driver_phone", "scheduled_date", "installation_notes"):
            if field in request.data:
                setattr(delivery, field, request.data[field])
        delivery.save()
        return Response(DeliverySerializer(delivery).data)
