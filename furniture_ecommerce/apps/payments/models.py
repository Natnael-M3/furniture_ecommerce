from decimal import Decimal
from django.conf import settings
from django.db import models


class Payment(models.Model):
    """Payment record linked exclusively to either a ready-made Order or a CustomOrder."""

    class Provider(models.TextChoices):
        CHAPA = "CHAPA", "Chapa"
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"

    class PaymentType(models.TextChoices):
        FULL = "FULL", "Full Payment"
        DEPOSIT = "DEPOSIT", "Deposit"
        BALANCE = "BALANCE", "Balance"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payments",
    )
    ready_made_order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payments",
    )
    custom_order = models.ForeignKey(
        "custom_furniture.CustomOrder",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payments",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="ETB")
    payment_provider = models.CharField(
        max_length=20, choices=Provider.choices, default=Provider.CHAPA
    )
    transaction_reference = models.CharField(max_length=120, unique=True)
    payment_type = models.CharField(
        max_length=20, choices=PaymentType.choices, default=PaymentType.FULL
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    checkout_url = models.URLField(blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(ready_made_order__isnull=False, custom_order__isnull=True)
                    | models.Q(ready_made_order__isnull=True, custom_order__isnull=False)
                ),
                name="chk_payment_exactly_one_order_type",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=Decimal("0.00")),
                name="chk_payment_amount_positive",
            ),
        ]

    def __str__(self):
        return f"{self.transaction_reference} ({self.amount} {self.currency} - {self.status})"


class PaymentAttempt(models.Model):
    """Individual initialization or verification attempt against Chapa."""

    payment = models.ForeignKey(
        Payment, on_delete=models.CASCADE, related_name="attempts"
    )
    attempt_reference = models.CharField(max_length=120, unique=True)
    status = models.CharField(max_length=30)
    gateway_response = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.attempt_reference} ({self.status})"


class PaymentWebhookEvent(models.Model):
    """Idempotent log of incoming Chapa webhook events."""

    event_reference = models.CharField(max_length=160, unique=True)
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"Webhook {self.event_reference} (processed={self.processed})"
