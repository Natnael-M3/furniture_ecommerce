from rest_framework import serializers

from apps.payments.models import Payment, PaymentAttempt


class PaymentAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentAttempt
        fields = ["id", "attempt_reference", "status", "gateway_response", "created_at"]


class PaymentSerializer(serializers.ModelSerializer):
    attempts = PaymentAttemptSerializer(many=True, read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "customer",
            "ready_made_order",
            "custom_order",
            "amount",
            "currency",
            "payment_provider",
            "transaction_reference",
            "payment_type",
            "status",
            "checkout_url",
            "paid_at",
            "created_at",
            "attempts",
        ]


class PaymentInitializeSerializer(serializers.Serializer):
    ready_made_order_id = serializers.IntegerField(required=False)
    custom_order_id = serializers.IntegerField(required=False)
    payment_type = serializers.ChoiceField(
        choices=Payment.PaymentType.choices, default=Payment.PaymentType.FULL
    )
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    return_url = serializers.URLField(required=False)
