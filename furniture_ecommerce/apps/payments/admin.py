from django.contrib import admin

from apps.payments.models import Payment, PaymentAttempt, PaymentWebhookEvent


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("transaction_reference", "customer", "amount", "currency", "payment_type", "status", "paid_at")
    list_filter = ("status", "payment_type", "payment_provider")
    search_fields = ("transaction_reference", "customer__email")


admin.site.register(PaymentAttempt)
admin.site.register(PaymentWebhookEvent)
