from decimal import Decimal
from django.conf import settings
from django.db import models


class ExpenseCategory(models.Model):
    """Categories for operating expenses (e.g., Showroom Rent, Workshop Rent, Electricity)."""

    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Expense categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class OperatingExpense(models.Model):
    """Business operating expenses including recurring rent and utilities."""

    class Frequency(models.TextChoices):
        ONE_TIME = "ONE_TIME", "One-Time"
        MONTHLY = "MONTHLY", "Monthly"
        YEARLY = "YEARLY", "Yearly"

    category = models.ForeignKey(
        ExpenseCategory, on_delete=models.PROTECT, related_name="expenses"
    )
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    expense_date = models.DateField()
    frequency = models.CharField(
        max_length=20, choices=Frequency.choices, default=Frequency.ONE_TIME
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="operating_expenses",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-expense_date", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=Decimal("0.00")),
                name="chk_expense_amount_positive",
            )
        ]

    def __str__(self):
        return f"{self.category.name}: {self.amount} ETB ({self.frequency})"


class AuditLog(models.Model):
    """Audit trail for administrative actions across business modules."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=64)
    changes = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} on {self.model_name}#{self.object_id}"
