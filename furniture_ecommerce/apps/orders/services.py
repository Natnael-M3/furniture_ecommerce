import uuid
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.cart.models import Cart
from apps.deliveries.models import Delivery
from apps.inventory.services import (
    commit_reserved_sale,
    get_locked_inventory,
    release_stock,
    reserve_stock,
)
from apps.orders.models import Order, OrderItem


def _generate_order_number():
    return f"ORD-{uuid.uuid4().hex[:10].upper()}"


@transaction.atomic
def checkout_cart_to_order(
    *,
    customer,
    delivery_address_snapshot,
    delivery_fee=Decimal("0.00"),
    discount=Decimal("0.00"),
    notes="",
):
    """Convert customer cart items into a PENDING_PAYMENT Order and reserve stock atomically."""
    cart = Cart.objects.filter(customer=customer).first()
    if not cart:
        raise ValidationError("Shopping cart is empty.")

    cart_items = list(
        cart.items.select_related("product_variant__product").order_by("product_variant_id")
    )
    if not cart_items:
        raise ValidationError("Shopping cart has no items.")

    order_number = _generate_order_number()
    order = Order.objects.create(
        order_number=order_number,
        customer=customer,
        discount=Decimal(discount).quantize(Decimal("0.01")),
        delivery_fee=Decimal(delivery_fee).quantize(Decimal("0.01")),
        delivery_address_snapshot=delivery_address_snapshot,
        notes=notes,
    )

    subtotal = Decimal("0.00")
    for item in cart_items:
        variant = item.product_variant
        if not variant.is_active or not variant.product.is_active:
            raise ValidationError(f"Variant {variant.sku} is no longer available.")

        inventory = get_locked_inventory(variant.id)
        reserve_stock(
            variant_id=variant.id,
            quantity=item.quantity,
            reference=order_number,
            user=customer,
        )

        line_subtotal = (variant.selling_price * Decimal(item.quantity)).quantize(Decimal("0.01"))
        OrderItem.objects.create(
            order=order,
            product_variant=variant,
            product_name_snapshot=variant.product.name,
            variant_snapshot=variant.variant_label or variant.sku,
            quantity=item.quantity,
            unit_selling_price=variant.selling_price,
            unit_cost_snapshot=inventory.average_unit_cost,
            subtotal=line_subtotal,
        )
        subtotal += line_subtotal

    total_amount = max(
        Decimal("0.00"), (subtotal - order.discount + order.delivery_fee).quantize(Decimal("0.01"))
    )
    order.subtotal = subtotal.quantize(Decimal("0.01"))
    order.total_amount = total_amount
    order.save(update_fields=["subtotal", "total_amount"])

    # Clear cart after creating order and reserving stock
    cart.items.all().delete()
    return order


@transaction.atomic
def confirm_order_payment(*, order_id, user=None):
    """Commit reserved stock as SOLD and transition order to CONFIRMED with a Delivery record."""
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.payment_status == Order.PaymentStatus.PAID:
        return order

    for item in order.items.select_related("product_variant").order_by("product_variant_id"):
        commit_reserved_sale(
            variant_id=item.product_variant_id,
            quantity=item.quantity,
            reference=order.order_number,
            user=user or order.customer,
        )

    order.payment_status = Order.PaymentStatus.PAID
    order.order_status = Order.OrderStatus.CONFIRMED
    order.save(update_fields=["payment_status", "order_status", "updated_at"])

    Delivery.objects.get_or_create(
        ready_made_order=order,
        defaults={
            "tracking_reference": f"TRK-{order.order_number}",
            "delivery_status": Delivery.Status.PENDING,
        },
    )
    return order


@transaction.atomic
def cancel_order_and_release_stock(*, order_id, user=None):
    """Cancel an unpaid order and release all reserved stock."""
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.order_status in {Order.OrderStatus.SHIPPED, Order.OrderStatus.DELIVERED}:
        raise ValidationError("Cannot cancel an order that has already shipped or been delivered.")
    if order.order_status == Order.OrderStatus.CANCELLED:
        return order

    if order.payment_status != Order.PaymentStatus.PAID:
        for item in order.items.order_by("product_variant_id"):
            release_stock(
                variant_id=item.product_variant_id,
                quantity=item.quantity,
                reference=order.order_number,
                user=user or order.customer,
            )

    order.order_status = Order.OrderStatus.CANCELLED
    if order.payment_status == Order.PaymentStatus.PENDING:
        order.payment_status = Order.PaymentStatus.FAILED
    order.save(update_fields=["order_status", "payment_status", "updated_at"])
    return order
