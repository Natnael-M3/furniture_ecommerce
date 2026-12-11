from decimal import Decimal
from django.conf import settings
from django.db import models


class ManufacturingCost(models.Model):
    """Workshop manufacturing batch cost for in-house produced furniture variants."""

    product_variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="manufacturing_costs",
    )
    batch_number = models.CharField(max_length=60, unique=True)
    material_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    labor_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    other_production_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    total_production_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    quantity_produced = models.PositiveIntegerField()
    unit_production_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    production_date = models.DateField()
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="manufacturing_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-production_date", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity_produced__gte=1),
                name="chk_mfg_qty_produced_gte_1",
            )
        ]

    def save(self, *args, **kwargs):
        self.total_production_cost = (
            self.material_cost + self.labor_cost + self.other_production_cost
        ).quantize(Decimal("0.01"))
        self.unit_production_cost = (
            self.total_production_cost / Decimal(self.quantity_produced)
        ).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Batch {self.batch_number} - {self.product_variant.sku} x{self.quantity_produced}"
