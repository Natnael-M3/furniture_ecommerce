import uuid
from decimal import Decimal
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.custom_furniture.models import CustomOrder
from apps.orders.models import Order
from apps.payments.models import Payment
from apps.payments.serializers import PaymentInitializeSerializer, PaymentSerializer
from apps.payments.services import (
    ChapaIntegrationError,
    initialize_chapa_payment,
    process_webhook_event,
    verify_and_apply_chapa_payment,
    verify_chapa_webhook_signature,
)


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "payment_type", "payment_provider"]

    def get_queryset(self):
        qs = Payment.objects.prefetch_related("attempts")
        if self.request.user.is_admin_user:
            return qs
        return qs.filter(customer=self.request.user)


class PaymentInitializeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PaymentInitializeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        rm_id = data.get("ready_made_order_id")
        co_id = data.get("custom_order_id")
        if bool(rm_id) == bool(co_id):
            return Response(
                {"detail": "Provide exactly one of ready_made_order_id or custom_order_id."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ready_made_order = None
        custom_order = None
        payment_type = data["payment_type"]

        if rm_id:
            ready_made_order = get_object_or_404(Order, pk=rm_id, customer=request.user)
            if ready_made_order.payment_status == Order.PaymentStatus.PAID:
                return Response(
                    {"detail": "Order is already paid."}, status=status.HTTP_400_BAD_REQUEST
                )
            amount = ready_made_order.total_amount
            payment_type = Payment.PaymentType.FULL
        else:
            custom_order = get_object_or_404(CustomOrder, pk=co_id, customer=request.user)
            if custom_order.balance_due <= Decimal("0.00"):
                return Response(
                    {"detail": "Custom order balance is already settled."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if payment_type == Payment.PaymentType.DEPOSIT:
                amount = data.get("amount") or custom_order.deposit_required
            elif payment_type == Payment.PaymentType.BALANCE:
                amount = data.get("amount") or custom_order.balance_due
            else:
                amount = data.get("amount") or custom_order.balance_due

        try:
            payment = initialize_chapa_payment(
                customer=request.user,
                amount=amount,
                payment_type=payment_type,
                ready_made_order=ready_made_order,
                custom_order=custom_order,
                return_url=data.get("return_url"),
            )
        except ChapaIntegrationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class PaymentVerifyView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, tx_ref):
        payment = get_object_or_404(Payment, transaction_reference=tx_ref)
        if not request.user.is_admin_user and payment.customer_id != request.user.id:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        try:
            verified = verify_and_apply_chapa_payment(tx_ref=tx_ref)
        except ChapaIntegrationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(PaymentSerializer(verified).data)


class ChapaWebhookView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        chapa_sig = request.headers.get("Chapa-Signature", "")
        x_chapa_sig = request.headers.get("x-chapa-signature", "")
        if not verify_chapa_webhook_signature(request.body, chapa_sig, x_chapa_sig):
            return Response({"detail": "Invalid webhook signature."}, status=status.HTTP_401_UNAUTHORIZED)
        payload = request.data if isinstance(request.data, dict) else {}
        tx_ref = payload.get("tx_ref") or payload.get("trx_ref") or f"EVT-{uuid.uuid4().hex[:10]}"
        event_ref = f"{tx_ref}:{payload.get('status', 'unknown')}"
        try:
            event = process_webhook_event(event_reference=event_ref, payload=payload)
        except Payment.DoesNotExist:
            return Response({"detail": "Payment not found."}, status=status.HTTP_404_NOT_FOUND)
        except ChapaIntegrationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response({"received": True, "processed": event.processed})

    def get(self, request):
        tx_ref = request.query_params.get("trx_ref") or request.query_params.get("tx_ref")
        if not tx_ref:
            return Response({"detail": "Missing tx_ref."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payment = verify_and_apply_chapa_payment(tx_ref=tx_ref)
        except Payment.DoesNotExist:
            return Response({"detail": "Payment not found."}, status=status.HTTP_404_NOT_FOUND)
        except ChapaIntegrationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(PaymentSerializer(payment).data)
