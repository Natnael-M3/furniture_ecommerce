from django.contrib import admin

from apps.finance.models import AuditLog, ExpenseCategory, OperatingExpense


@admin.register(OperatingExpense)
class OperatingExpenseAdmin(admin.ModelAdmin):
    list_display = ("category", "description", "amount", "frequency", "start_date", "is_active")
    list_filter = ("category", "frequency", "is_active")


admin.site.register(ExpenseCategory)
admin.site.register(AuditLog)
