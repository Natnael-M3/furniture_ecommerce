from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import StockMovement
from apps.inventory.services import receive_stock_with_weighted_avg
from apps.purchasing.models import Purchase


@transaction.atomic
def receive_purchase_order(*, purchase_id, user=None):
    """Receive a purchase order atomically, updating inventory and weighted-average cost."""
    purchase = Purchase.objects.select_for_update().get(pk=purchase_id)
    if purchase.status == Purchase.Status.RECEIVED:
        raise ValidationError("Purchase order has already been received.")
    if purchase.status == Purchase.Status.CANCELLED:
        raise ValidationError("Cannot receive a cancelled purchase order.")

    items = list(purchase.items.select_related("product_variant"))
    if not items:
        raise ValidationError("Purchase order has no items to receive.")

    total = Decimal("0.00")
    for item in items:
        receive_stock_with_weighted_avg(
            variant_id=item.product_variant_id,
            quantity=item.quantity,
            unit_cost=item.unit_cost,
            movement_type=StockMovement.MovementType.PURCHASE,
            reference=purchase.purchase_number,
            notes=f"Supplier: {purchase.supplier.name}",
            user=user,
        )
        total += item.total_cost

    purchase.total_amount = total.quantize(Decimal("0.01"))
    purchase.status = Purchase.Status.RECEIVED
    purchase.received_at = timezone.now()
    purchase.save(update_fields=["total_amount", "status", "received_at"])
    return purchase
