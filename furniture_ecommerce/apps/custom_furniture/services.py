import uuid
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.custom_furniture.models import CustomFurnitureRequest, CustomOrder, Quotation
from apps.deliveries.models import Delivery


@transaction.atomic
def accept_quotation_to_custom_order(*, quotation_id, customer, delivery_address_snapshot=None):
    """Customer accepts a SENT quotation, transitioning it to a confirmed CustomOrder."""
    quotation = (
        Quotation.objects.select_for_update()
        .select_related("request")
        .get(pk=quotation_id)
    )
    custom_request = quotation.request

    if custom_request.customer_id != customer.id and not customer.is_admin_user:
        raise ValidationError("You do not have permission to accept this quotation.")
    if quotation.status != Quotation.Status.SENT:
        raise ValidationError("Only a SENT quotation can be accepted.")
    if quotation.valid_until < timezone.localdate():
        quotation.status = Quotation.Status.EXPIRED
        quotation.save(update_fields=["status", "updated_at"])
        raise ValidationError("This quotation has expired.")
    if hasattr(custom_request, "custom_order"):
        raise ValidationError("A custom order has already been created for this request.")

    quotation.status = Quotation.Status.ACCEPTED
    quotation.save(update_fields=["status", "updated_at"])

    custom_request.status = CustomFurnitureRequest.Status.ACCEPTED
    custom_request.save(update_fields=["status", "updated_at"])

    order_number = f"CUS-{uuid.uuid4().hex[:10].upper()}"
    custom_order = CustomOrder.objects.create(
        order_number=order_number,
        customer=custom_request.customer,
        request=custom_request,
        accepted_quotation=quotation,
        total_amount=quotation.total_amount,
        deposit_required=quotation.deposit_amount,
        deposit_paid=Decimal("0.00"),
        balance_due=quotation.total_amount,
        production_status=CustomOrder.ProductionStatus.QUOTATION_ACCEPTED,
        delivery_address_snapshot=delivery_address_snapshot or {},
    )
    Delivery.objects.create(
        custom_order=custom_order,
        tracking_reference=f"TRK-{order_number}",
        delivery_status=Delivery.Status.PENDING,
    )
    return custom_order


@transaction.atomic
def reject_quotation(*, quotation_id, customer):
    """Customer rejects a SENT quotation so admin can revise or close."""
    quotation = Quotation.objects.select_for_update().select_related("request").get(pk=quotation_id)
    if quotation.request.customer_id != customer.id and not customer.is_admin_user:
        raise ValidationError("You do not have permission to reject this quotation.")
    if quotation.status != Quotation.Status.SENT:
        raise ValidationError("Only a SENT quotation can be rejected.")

    quotation.status = Quotation.Status.REJECTED
    quotation.save(update_fields=["status", "updated_at"])
    quotation.request.status = CustomFurnitureRequest.Status.REJECTED
    quotation.request.save(update_fields=["status", "updated_at"])
    return quotation


@transaction.atomic
def request_quotation_revision(*, quotation_id, customer, notes=""):
    """Customer asks for a quotation revision, looping back to admin quotation preparation."""
    quotation = Quotation.objects.select_for_update().select_related("request").get(pk=quotation_id)
    if quotation.request.customer_id != customer.id and not customer.is_admin_user:
        raise ValidationError("You do not have permission to revise this quotation.")
    if quotation.status != Quotation.Status.SENT:
        raise ValidationError("Only a SENT quotation can be sent back for revision.")

    quotation.status = Quotation.Status.REVISED
    if notes:
        quotation.admin_notes = f"{quotation.admin_notes}\n[Customer Revision Request]: {notes}".strip()
    quotation.save(update_fields=["status", "admin_notes", "updated_at"])
    quotation.request.status = CustomFurnitureRequest.Status.CONTACTED
    quotation.request.save(update_fields=["status", "updated_at"])
    return quotation


@transaction.atomic
def apply_custom_order_payment(*, custom_order_id, amount):
    """Apply a verified payment amount toward a custom order's deposit and balance."""
    custom_order = CustomOrder.objects.select_for_update().get(pk=custom_order_id)
    amount = Decimal(amount).quantize(Decimal("0.01"))
    new_paid = custom_order.deposit_paid + amount
    custom_order.deposit_paid = min(custom_order.total_amount, new_paid)
    custom_order.balance_due = max(
        Decimal("0.00"), (custom_order.total_amount - custom_order.deposit_paid).quantize(Decimal("0.01"))
    )

    if (
        custom_order.deposit_paid >= custom_order.deposit_required
        and custom_order.production_status == CustomOrder.ProductionStatus.QUOTATION_ACCEPTED
    ):
        custom_order.production_status = CustomOrder.ProductionStatus.DEPOSIT_PAID

    custom_order.save(
        update_fields=["deposit_paid", "balance_due", "production_status", "updated_at"]
    )
    return custom_order
