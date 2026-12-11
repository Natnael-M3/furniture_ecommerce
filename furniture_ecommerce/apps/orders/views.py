from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import CustomerAddress
from apps.accounts.permissions import IsAdminOrStaff, IsOwnerOrAdmin
from apps.orders.models import Order, ReturnRequest
from apps.orders.serializers import (
    CheckoutInputSerializer,
    OrderSerializer,
    ReturnRequestSerializer,
)
from apps.orders.services import cancel_order_and_release_stock, checkout_cart_to_order


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    filterset_fields = ["order_status", "payment_status"]
    search_fields = ["order_number", "customer__email"]

    def get_queryset(self):
        qs = Order.objects.select_related("customer").prefetch_related("items")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(customer=self.request.user)

    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request, pk=None):
        order = self.get_object()
        try:
            updated = cancel_order_and_release_stock(order_id=order.id, user=request.user)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        return Response(OrderSerializer(updated).data)

    @action(
        detail=True,
        methods=["patch"],
        url_path="status",
        permission_classes=[IsAdminOrStaff],
    )
    def update_status(self, request, pk=None):
        order = self.get_object()
        new_status = request.data.get("order_status")
        if new_status not in Order.OrderStatus.values:
            return Response({"detail": "Invalid order status."}, status=status.HTTP_400_BAD_REQUEST)
        order.order_status = new_status
        order.save(update_fields=["order_status", "updated_at"])
        return Response(OrderSerializer(order).data)


class CheckoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = CheckoutInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        address_snapshot = data.get("delivery_address")
        if data.get("address_id"):
            addr = get_object_or_404(CustomerAddress, pk=data["address_id"], user=request.user)
            address_snapshot = addr.to_snapshot()
        if not address_snapshot:
            return Response(
                {"detail": "Provide either address_id or delivery_address."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            order = checkout_cart_to_order(
                customer=request.user,
                delivery_address_snapshot=address_snapshot,
                delivery_fee=data["delivery_fee"],
                discount=data["discount"],
                notes=data["notes"],
            )
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class ReturnRequestViewSet(viewsets.ModelViewSet):
    serializer_class = ReturnRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = ReturnRequest.objects.select_related("order_item__order", "customer")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(customer=self.request.user)

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)

    @action(
        detail=True,
        methods=["patch"],
        url_path="review",
        permission_classes=[IsAdminOrStaff],
    )
    def review(self, request, pk=None):
        ret = self.get_object()
        new_status = request.data.get("status")
        if new_status not in ReturnRequest.Status.values:
            return Response({"detail": "Invalid status."}, status=status.HTTP_400_BAD_REQUEST)
        ret.status = new_status
        if "refund_amount" in request.data:
            ret.refund_amount = request.data["refund_amount"]
        if "admin_notes" in request.data:
            ret.admin_notes = request.data["admin_notes"]
        ret.save()
        return Response(ReturnRequestSerializer(ret).data)
