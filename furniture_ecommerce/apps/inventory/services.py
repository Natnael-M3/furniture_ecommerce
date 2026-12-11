from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import (
    Inventory,
    MaterialMovement,
    RawMaterial,
    RestockNotification,
    StockMovement,
)


@transaction.atomic
def get_locked_inventory(variant_id):
    """Fetch and lock the Inventory row for a variant, creating it if absent."""
    inventory, _ = Inventory.objects.select_for_update().get_or_create(
        variant_id=variant_id,
        defaults={"quantity_on_hand": 0, "quantity_reserved": 0},
    )
    return inventory


@transaction.atomic
def receive_stock_with_weighted_avg(
    *,
    variant_id,
    quantity,
    unit_cost,
    movement_type=StockMovement.MovementType.PURCHASE,
    reference="",
    notes="",
    user=None,
):
    """Increase on-hand stock and update weighted-average unit cost atomically."""
    if quantity <= 0:
        raise ValidationError("Received quantity must be positive.")
    unit_cost = Decimal(unit_cost)
    if unit_cost < Decimal("0.00"):
        raise ValidationError("Unit cost cannot be negative.")

    inventory = get_locked_inventory(variant_id)
    prev_qty = inventory.quantity_on_hand
    prev_cost = inventory.average_unit_cost
    new_qty = prev_qty + quantity

    if new_qty > 0:
        total_value = (Decimal(prev_qty) * prev_cost) + (Decimal(quantity) * unit_cost)
        inventory.average_unit_cost = (total_value / Decimal(new_qty)).quantize(Decimal("0.01"))
    inventory.quantity_on_hand = new_qty
    inventory.save(update_fields=["quantity_on_hand", "average_unit_cost", "updated_at"])

    StockMovement.objects.create(
        variant_id=variant_id,
        movement_type=movement_type,
        quantity=quantity,
        unit_cost=unit_cost,
        reference=reference,
        notes=notes,
        created_by=user,
    )

    if inventory.quantity_available > 0:
        RestockNotification.objects.filter(
            variant_id=variant_id, is_notified=False
        ).update(is_notified=True, notified_at=timezone.now())

    return inventory


@transaction.atomic
def reserve_stock(*, variant_id, quantity, reference="", user=None):
    """Reserve stock during checkout/payment initialization using row-level locking."""
    if quantity <= 0:
        raise ValidationError("Reservation quantity must be positive.")

    inventory = get_locked_inventory(variant_id)
    if inventory.quantity_available < quantity:
        raise ValidationError(
            f"Insufficient stock for SKU {inventory.variant.sku}. "
            f"Available: {inventory.quantity_available}, requested: {quantity}."
        )

    inventory.quantity_reserved += quantity
    inventory.save(update_fields=["quantity_reserved", "updated_at"])

    StockMovement.objects.create(
        variant_id=variant_id,
        movement_type=StockMovement.MovementType.RESERVATION,
        quantity=quantity,
        unit_cost=inventory.average_unit_cost,
        reference=reference,
        created_by=user,
    )
    return inventory


@transaction.atomic
def release_stock(*, variant_id, quantity, reference="", user=None):
    """Release reserved stock when payment expires or a pending order is cancelled."""
    if quantity <= 0:
        raise ValidationError("Release quantity must be positive.")

    inventory = get_locked_inventory(variant_id)
    release_qty = min(quantity, inventory.quantity_reserved)
    if release_qty == 0:
        return inventory

    inventory.quantity_reserved -= release_qty
    inventory.save(update_fields=["quantity_reserved", "updated_at"])

    StockMovement.objects.create(
        variant_id=variant_id,
        movement_type=StockMovement.MovementType.RELEASE,
        quantity=release_qty,
        unit_cost=inventory.average_unit_cost,
        reference=reference,
        created_by=user,
    )
    return inventory


@transaction.atomic
def commit_reserved_sale(*, variant_id, quantity, reference="", user=None):
    """Convert reserved stock into an actual sale upon verified payment."""
    if quantity <= 0:
        raise ValidationError("Sale quantity must be positive.")

    inventory = get_locked_inventory(variant_id)
    if inventory.quantity_on_hand < quantity:
        raise ValidationError(f"Insufficient on-hand stock for SKU {inventory.variant.sku}.")

    deduct_reserved = min(quantity, inventory.quantity_reserved)
    inventory.quantity_reserved -= deduct_reserved
    inventory.quantity_on_hand -= quantity
    inventory.save(update_fields=["quantity_on_hand", "quantity_reserved", "updated_at"])

    StockMovement.objects.create(
        variant_id=variant_id,
        movement_type=StockMovement.MovementType.SALE,
        quantity=-quantity,
        unit_cost=inventory.average_unit_cost,
        reference=reference,
        created_by=user,
    )
    return inventory


@transaction.atomic
def adjust_stock(*, variant_id, delta, movement_type=StockMovement.MovementType.ADJUSTMENT, reference="", notes="", user=None):
    """Manual stock adjustment or damage write-off."""
    inventory = get_locked_inventory(variant_id)
    new_on_hand = inventory.quantity_on_hand + delta
    if new_on_hand < inventory.quantity_reserved:
        raise ValidationError(
            "Adjustment would drop on-hand stock below currently reserved quantity."
        )
    inventory.quantity_on_hand = new_on_hand
    inventory.save(update_fields=["quantity_on_hand", "updated_at"])

    StockMovement.objects.create(
        variant_id=variant_id,
        movement_type=movement_type,
        quantity=delta,
        unit_cost=inventory.average_unit_cost,
        reference=reference,
        notes=notes,
        created_by=user,
    )
    return inventory


@transaction.atomic
def material_stock_in(*, material_id, quantity, unit_cost, reference="", notes="", user=None):
    """Receive workshop raw materials and update weighted-average unit cost."""
    qty = Decimal(quantity).quantize(Decimal("0.01"))
    cost = Decimal(unit_cost).quantize(Decimal("0.01"))
    if qty <= Decimal("0.00"):
        raise ValidationError("Stock-in quantity must be positive.")
    if cost < Decimal("0.00"):
        raise ValidationError("Unit cost cannot be negative.")

    material = RawMaterial.objects.select_for_update().get(pk=material_id)
    prev_qty = material.quantity_on_hand
    new_qty = prev_qty + qty
    total_val = (prev_qty * material.unit_cost) + (qty * cost)
    material.unit_cost = (total_val / new_qty).quantize(Decimal("0.01"))
    material.quantity_on_hand = new_qty
    material.save(update_fields=["quantity_on_hand", "unit_cost", "updated_at"])

    MaterialMovement.objects.create(
        material=material,
        movement_type=MaterialMovement.MovementType.STOCK_IN,
        quantity=qty,
        unit_cost=cost,
        reference=reference,
        notes=notes,
        created_by=user,
    )
    return material


@transaction.atomic
def material_stock_out(
    *,
    material_id,
    quantity,
    movement_type=MaterialMovement.MovementType.STOCK_OUT,
    reference="",
    notes="",
    user=None,
):
    """Issue workshop raw materials for production/custom orders or write off damage."""
    qty = Decimal(quantity).quantize(Decimal("0.01"))
    if qty <= Decimal("0.00"):
        raise ValidationError("Stock-out quantity must be positive.")

    material = RawMaterial.objects.select_for_update().get(pk=material_id)
    if material.quantity_on_hand < qty:
        raise ValidationError(
            f"Insufficient {material.name}: on hand {material.quantity_on_hand} {material.unit}, requested {qty}."
        )
    material.quantity_on_hand = (material.quantity_on_hand - qty).quantize(Decimal("0.01"))
    material.save(update_fields=["quantity_on_hand", "updated_at"])

    MaterialMovement.objects.create(
        material=material,
        movement_type=movement_type,
        quantity=-qty,
        unit_cost=material.unit_cost,
        reference=reference,
        notes=notes,
        created_by=user,
    )
    return material
