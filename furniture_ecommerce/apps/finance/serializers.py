from rest_framework import serializers

from apps.finance.models import AuditLog, ExpenseCategory, OperatingExpense


class ExpenseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseCategory
        fields = ["id", "name", "description", "is_active"]


class OperatingExpenseSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = OperatingExpense
        fields = [
            "id",
            "category",
            "category_name",
            "description",
            "amount",
            "expense_date",
            "frequency",
            "start_date",
            "end_date",
            "is_active",
            "created_by",
            "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]

    def create(self, validated_data):
        request = self.context.get("request")
        user = request.user if request and request.user.is_authenticated else None
        return OperatingExpense.objects.create(created_by=user, **validated_data)


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "actor", "actor_email", "action", "model_name", "object_id", "changes", "created_at"]
