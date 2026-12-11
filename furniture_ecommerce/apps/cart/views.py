from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart, CartItem
from apps.cart.serializers import CartItemSerializer, CartSerializer
from apps.catalog.models import ProductVariant
from apps.inventory.models import Inventory


def _available_for_variant(variant):
    try:
        return variant.inventory.quantity_available
    except Inventory.DoesNotExist:
        return 0


class CartDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(customer=request.user)
        cart = Cart.objects.prefetch_related(
            "items__product_variant__product",
            "items__product_variant__inventory",
            "items__product_variant__attribute_values__attribute_value",
        ).get(pk=cart.pk)
        return Response(CartSerializer(cart).data)


class CartItemAddView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        variant_id = request.data.get("product_variant")
        try:
            quantity = int(request.data.get("quantity", 1))
        except (TypeError, ValueError):
            return Response({"detail": "Invalid quantity."}, status=status.HTTP_400_BAD_REQUEST)

        if quantity < 1:
            return Response({"detail": "Quantity must be at least 1."}, status=status.HTTP_400_BAD_REQUEST)

        variant = get_object_or_404(ProductVariant, pk=variant_id, is_active=True, product__is_active=True)
        available = _available_for_variant(variant)
        cart, _ = Cart.objects.get_or_create(customer=request.user)
        existing = CartItem.objects.filter(cart=cart, product_variant=variant).first()
        desired_qty = (existing.quantity if existing else 0) + quantity

        if available <= 0:
            return Response({"detail": "This furniture variant is out of stock."}, status=status.HTTP_400_BAD_REQUEST)
        if desired_qty > available:
            return Response(
                {"detail": f"Only {available} units available in stock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if existing:
            existing.quantity = desired_qty
            existing.save(update_fields=["quantity"])
            item = existing
        else:
            item = CartItem.objects.create(cart=cart, product_variant=variant, quantity=quantity)

        return Response(CartItemSerializer(item).data, status=status.HTTP_201_CREATED)


class CartItemDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        cart, _ = Cart.objects.get_or_create(customer=request.user)
        item = get_object_or_404(CartItem, pk=pk, cart=cart)
        try:
            quantity = int(request.data.get("quantity", 0))
        except (TypeError, ValueError):
            return Response({"detail": "Invalid quantity."}, status=status.HTTP_400_BAD_REQUEST)

        if quantity < 1:
            return Response({"detail": "Quantity must be at least 1."}, status=status.HTTP_400_BAD_REQUEST)

        available = _available_for_variant(item.product_variant)
        if quantity > available:
            return Response(
                {"detail": f"Requested quantity exceeds available stock ({available})."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        item.quantity = quantity
        item.save(update_fields=["quantity"])
        return Response(CartItemSerializer(item).data)

    def delete(self, request, pk):
        cart, _ = Cart.objects.get_or_create(customer=request.user)
        item = get_object_or_404(CartItem, pk=pk, cart=cart)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
