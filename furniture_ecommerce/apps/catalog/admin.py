from django.contrib import admin

from apps.catalog.models import (
    AttributeValue,
    Category,
    Product,
    ProductAttribute,
    ProductImage,
    ProductVariant,
    VariantAttributeValue,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent_category", "slug", "is_active")
    list_filter = ("is_active", "parent_category")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "product_code", "category", "sales_type", "is_active", "is_featured")
    list_filter = ("category", "is_active", "is_featured")
    search_fields = ("name", "product_code", "slug")


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("sku", "product", "selling_price", "is_active")
    list_filter = ("is_active",)
    search_fields = ("sku", "product__name")


admin.site.register(ProductAttribute)
admin.site.register(AttributeValue)
admin.site.register(VariantAttributeValue)
admin.site.register(ProductImage)
