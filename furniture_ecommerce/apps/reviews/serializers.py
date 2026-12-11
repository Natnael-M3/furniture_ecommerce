from rest_framework import serializers

from apps.orders.models import Order, OrderItem
from apps.reviews.models import Review


class ReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "customer",
            "customer_name",
            "product",
            "rating",
            "comment",
            "is_verified_purchase",
            "created_at",
        ]
        read_only_fields = ["id", "customer", "is_verified_purchase", "created_at"]

    def validate(self, attrs):
        user = self.context["request"].user
        product = attrs.get("product") or getattr(self.instance, "product", None)
        if not self.instance:
            has_purchased = OrderItem.objects.filter(
                order__customer=user,
                order__order_status=Order.OrderStatus.DELIVERED,
                product_variant__product=product,
            ).exists()
            if not has_purchased:
                raise serializers.ValidationError(
                    "Only customers with a delivered order for this product can submit a review."
                )
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        return Review.objects.create(
            customer=user, is_verified_purchase=True, **validated_data
        )
