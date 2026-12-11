from django.db import transaction

from apps.inventory.models import StockMovement
from apps.inventory.services import receive_stock_with_weighted_avg
from apps.manufacturing.models import ManufacturingCost


@transaction.atomic
def record_manufacturing_batch(
    *,
    variant,
    batch_number,
    material_cost,
    labor_cost,
    other_production_cost,
    quantity_produced,
    production_date,
    notes="",
    user=None,
):
    """Record a workshop manufacturing batch and add produced units into inventory."""
    batch = ManufacturingCost.objects.create(
        product_variant=variant,
        batch_number=batch_number,
        material_cost=material_cost,
        labor_cost=labor_cost,
        other_production_cost=other_production_cost,
        quantity_produced=quantity_produced,
        production_date=production_date,
        notes=notes,
        recorded_by=user,
    )
    receive_stock_with_weighted_avg(
        variant_id=variant.id,
        quantity=batch.quantity_produced,
        unit_cost=batch.unit_production_cost,
        movement_type=StockMovement.MovementType.PRODUCTION,
        reference=batch.batch_number,
        notes=f"Workshop batch produced on {batch.production_date}",
        user=user,
    )
    return batch
