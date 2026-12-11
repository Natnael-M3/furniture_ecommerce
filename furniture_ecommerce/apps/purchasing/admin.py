from django.contrib import admin

from apps.purchasing.models import Purchase, PurchaseItem, Supplier


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 1


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ("purchase_number", "supplier", "purchase_date", "total_amount", "status")
    list_filter = ("status", "supplier")
    inlines = [PurchaseItemInline]


admin.site.register(Supplier)
