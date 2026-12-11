from django.db import models


class Delivery(models.Model):
    """Delivery and installation tracking for either a ready-made Order or a CustomOrder."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SCHEDULED = "SCHEDULED", "Scheduled"
        IN_TRANSIT = "IN_TRANSIT", "In Transit"
        DELIVERED = "DELIVERED", "Delivered"
        FAILED = "FAILED", "Failed"

    ready_made_order = models.OneToOneField(
        "orders.Order",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="delivery",
    )
    custom_order = models.OneToOneField(
        "custom_furniture.CustomOrder",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="delivery",
    )
    delivery_status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    tracking_reference = models.CharField(max_length=80, unique=True)
    driver_name = models.CharField(max_length=120, blank=True)
    driver_phone = models.CharField(max_length=30, blank=True)
    scheduled_date = models.DateField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    installation_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Deliveries"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(ready_made_order__isnull=False, custom_order__isnull=True)
                    | models.Q(ready_made_order__isnull=True, custom_order__isnull=False)
                ),
                name="chk_delivery_exactly_one_order_type",
            )
        ]

    def __str__(self):
        return f"Delivery {self.tracking_reference} ({self.delivery_status})"
