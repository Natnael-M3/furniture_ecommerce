from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import CustomerAddress

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    is_admin_user = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "phone",
            "role",
            "is_staff",
            "is_superuser",
            "is_admin_user",
            "is_active",
            "date_joined",
        ]
        read_only_fields = [
            "id",
            "role",
            "is_staff",
            "is_superuser",
            "is_admin_user",
            "is_active",
            "date_joined",
        ]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "phone", "password"]

    def validate_email(self, value):
        normalized = (value or "").strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def create(self, validated_data):
        return User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"].strip(),
            phone=validated_data.get("phone", "").strip(),
            role=User.Role.CUSTOMER,
        )


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        email_field = self.username_field
        if email_field in attrs and isinstance(attrs[email_field], str):
            raw_email = attrs[email_field].strip()
            matched_user = User.objects.filter(email__iexact=raw_email).first()
            attrs[email_field] = matched_user.email if matched_user else raw_email.lower()
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data


class CustomerAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress
        fields = [
            "id",
            "label",
            "recipient_name",
            "phone",
            "city",
            "sub_city",
            "address_line",
            "notes",
            "is_default",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        user = self.context["request"].user
        if validated_data.get("is_default"):
            CustomerAddress.objects.filter(user=user, is_default=True).update(is_default=False)
        return CustomerAddress.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        if validated_data.get("is_default"):
            CustomerAddress.objects.filter(user=instance.user, is_default=True).exclude(
                pk=instance.pk
            ).update(is_default=False)
        return super().update(instance, validated_data)
