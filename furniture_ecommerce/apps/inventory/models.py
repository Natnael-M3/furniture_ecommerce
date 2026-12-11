from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import F


class Inventory(models.Model):
    """Live variant-level inventory with reservation support and weighted-average unit cost."""

    variant = models.OneToOneField(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        related_name="inventory",
    )
    quantity_on_hand = models.PositiveIntegerField(default=0)
    quantity_reserved = models.PositiveIntegerField(default=0)
    average_unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    reorder_level = models.PositiveIntegerField(default=2)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Inventories"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity_reserved__lte=F("quantity_on_hand")),
                name="chk_reserved_lte_on_hand",
            )
        ]

    def __str__(self):
        return f"{self.variant.sku}: on_hand={self.quantity_on_hand}, reserved={self.quantity_reserved}"

    @property
    def quantity_available(self):
        return max(0, self.quantity_on_hand - self.quantity_reserved)

    @property
    def is_low_stock(self):
        return self.quantity_available <= self.reorder_level


class StockMovement(models.Model):
    """Immutable audit trail for all inventory changes."""

    class MovementType(models.TextChoices):
        PURCHASE = "PURCHASE", "Purchase"
        PRODUCTION = "PRODUCTION", "Production"
        SALE = "SALE", "Sale"
        RETURN = "RETURN", "Return"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"
        DAMAGE = "DAMAGE", "Damage"
        RESERVATION = "RESERVATION", "Reservation"
        RELEASE = "RELEASE", "Release"

    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity = models.IntegerField()
    unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    reference = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.movement_type} ({self.quantity}) - {self.variant.sku}"


class RestockNotification(models.Model):
    """Customer subscription to be notified when an out-of-stock variant is replenished."""

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="restock_notifications",
    )
    email = models.EmailField()
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        related_name="restock_notifications",
    )
    is_notified = models.BooleanField(default=False)
    notified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["variant", "email"],
                condition=models.Q(is_notified=False),
                name="uniq_pending_restock_alert",
            )
        ]

    def __str__(self):
        return f"Restock alert {self.email} -> {self.variant.sku}"


class RawMaterial(models.Model):
    """Workshop raw materials (timber, MDF, foam, fabric, hardware) with stock tracking."""

    class Unit(models.TextChoices):
        PCS = "pcs", "Pieces"
        SQM = "sqm", "Square Meters"
        METERS = "meters", "Meters"
        LITERS = "liters", "Liters"
        KG = "kg", "Kilograms"

    name = models.CharField(max_length=150)
    sku = models.CharField(max_length=60, unique=True)
    unit = models.CharField(max_length=20, choices=Unit.choices, default=Unit.PCS)
    quantity_on_hand = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    reorder_level = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("5.00")
    )
    unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    supplier = models.ForeignKey(
        "purchasing.Supplier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raw_materials",
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.quantity_on_hand} {self.unit})"

    @property
    def is_low_stock(self):
        return self.quantity_on_hand <= self.reorder_level


class MaterialMovement(models.Model):
    """Audit trail for workshop raw material Stock In and Stock Out transactions."""

    class MovementType(models.TextChoices):
        STOCK_IN = "STOCK_IN", "Stock In"
        STOCK_OUT = "STOCK_OUT", "Stock Out"
        DAMAGE = "DAMAGE", "Damage / Waste"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    material = models.ForeignKey(
        RawMaterial, on_delete=models.CASCADE, related_name="movements"
    )
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    reference = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="material_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.movement_type} {self.quantity} {self.material.unit} - {self.material.name}"
