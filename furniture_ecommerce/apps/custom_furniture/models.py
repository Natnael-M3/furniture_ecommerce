from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class CustomDesign(models.Model):
    """Admin-curated custom furniture design inspiration displayed in the gallery."""

    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        "catalog.Category",
        on_delete=models.PROTECT,
        related_name="custom_designs",
    )
    description = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to="custom_designs/", null=True, blank=True)
    reference_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class CustomDesignImage(models.Model):
    """Additional gallery images for a CustomDesign."""

    design = models.ForeignKey(
        CustomDesign, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="custom_designs/gallery/")
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]


class CustomFurnitureRequest(models.Model):
    """Customer custom furniture booking / quotation request (NOT yet a confirmed order)."""

    class ContactMethod(models.TextChoices):
        PHONE = "PHONE", "Phone"
        EMAIL = "EMAIL", "Email"
        WHATSAPP = "WHATSAPP", "WhatsApp"

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        CONTACTED = "CONTACTED", "Contacted"
        QUOTED = "QUOTED", "Quoted"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    request_number = models.CharField(max_length=60, unique=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="custom_requests",
    )
    selected_design = models.ForeignKey(
        CustomDesign,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requests",
    )
    furniture_type = models.ForeignKey(
        "catalog.Category",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="custom_requests",
    )
    description = models.TextField()
    preferred_material = models.CharField(max_length=120, blank=True)
    preferred_color = models.CharField(max_length=80, blank=True)
    width = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    height = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    depth = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    customer_reference_url = models.URLField(blank=True)
    contact_phone = models.CharField(max_length=30)
    preferred_contact_method = models.CharField(
        max_length=20, choices=ContactMethod.choices, default=ContactMethod.PHONE
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SUBMITTED
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.request_number} ({self.status})"


class CustomRequestImage(models.Model):
    """Reference photos uploaded by the customer with their custom request."""

    request = models.ForeignKey(
        CustomFurnitureRequest, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="custom_requests/")
    uploaded_at = models.DateTimeField(auto_now_add=True)


class Quotation(models.Model):
    """Business quotation prepared by admin for a CustomFurnitureRequest."""

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SENT = "SENT", "Sent"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        EXPIRED = "EXPIRED", "Expired"
        REVISED = "REVISED", "Revised"

    request = models.ForeignKey(
        CustomFurnitureRequest, on_delete=models.CASCADE, related_name="quotations"
    )
    quotation_number = models.CharField(max_length=60, unique=True)
    material_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    labor_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    other_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    delivery_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    total_amount = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    deposit_amount = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    balance_amount = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    valid_until = models.DateField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_amount__gte=Decimal("0.00"))
                & models.Q(deposit_amount__gte=Decimal("0.00"))
                & models.Q(balance_amount__gte=Decimal("0.00")),
                name="chk_quotation_amounts_non_neg",
            )
        ]

    def save(self, *args, **kwargs):
        if self.total_amount == Decimal("0.00"):
            self.total_amount = (
                self.material_cost + self.labor_cost + self.other_cost + self.delivery_cost
            ).quantize(Decimal("0.01"))
        if self.deposit_amount == Decimal("0.00"):
            self.deposit_amount = (self.total_amount * Decimal("0.50")).quantize(Decimal("0.01"))
        self.balance_amount = max(
            Decimal("0.00"), (self.total_amount - self.deposit_amount).quantize(Decimal("0.01"))
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quotation_number} - {self.total_amount} ETB ({self.status})"


class CustomOrder(models.Model):
    """Confirmed custom furniture order created ONLY after customer accepts a Quotation."""

    class ProductionStatus(models.TextChoices):
        QUOTATION_ACCEPTED = "QUOTATION_ACCEPTED", "Quotation Accepted"
        DEPOSIT_PAID = "DEPOSIT_PAID", "Deposit Paid"
        IN_PRODUCTION = "IN_PRODUCTION", "In Production"
        QUALITY_CHECK = "QUALITY_CHECK", "Quality Check"
        READY = "READY", "Ready"
        DELIVERED = "DELIVERED", "Delivered"
        CANCELLED = "CANCELLED", "Cancelled"

    class DeliveryStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SCHEDULED = "SCHEDULED", "Scheduled"
        IN_TRANSIT = "IN_TRANSIT", "In Transit"
        DELIVERED = "DELIVERED", "Delivered"

    order_number = models.CharField(max_length=60, unique=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="custom_orders",
    )
    request = models.OneToOneField(
        CustomFurnitureRequest,
        on_delete=models.PROTECT,
        related_name="custom_order",
    )
    accepted_quotation = models.OneToOneField(
        Quotation,
        on_delete=models.PROTECT,
        related_name="custom_order",
    )
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    deposit_required = models.DecimalField(max_digits=14, decimal_places=2)
    deposit_paid = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    balance_due = models.DecimalField(max_digits=14, decimal_places=2)
    production_status = models.CharField(
        max_length=25,
        choices=ProductionStatus.choices,
        default=ProductionStatus.QUOTATION_ACCEPTED,
    )
    delivery_status = models.CharField(
        max_length=20,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.PENDING,
    )
    delivery_address_snapshot = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"CustomOrder {self.order_number} ({self.production_status})"


class DesignArt(models.Model):
    """International & curated furniture design art inspirations posted by Admin."""

    title = models.CharField(max_length=200)
    origin_country = models.CharField(max_length=100, default="Italy")
    category = models.ForeignKey(
        "catalog.Category",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="design_arts",
    )
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="design_arts/", null=True, blank=True)
    estimated_price = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    lead_time_days = models.PositiveIntegerField(default=21)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.origin_country})"


class DesignArtBooking(models.Model):
    """Customer booking for an international DesignArt piece, reviewed and accepted by Admin."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Admin Review"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        IN_PROGRESS = "IN_PROGRESS", "In Production"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    booking_number = models.CharField(max_length=60, unique=True)
    design_art = models.ForeignKey(
        DesignArt, on_delete=models.PROTECT, related_name="bookings"
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="art_bookings",
    )
    contact_phone = models.CharField(max_length=30)
    preferred_color = models.CharField(max_length=80, blank=True)
    preferred_material = models.CharField(max_length=120, blank=True)
    dimensions_notes = models.CharField(max_length=200, blank=True)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    notes = models.TextField(blank=True)
    agreed_price = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.booking_number} - {self.design_art.title} ({self.status})"
