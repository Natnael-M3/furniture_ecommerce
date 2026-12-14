from decimal import Decimal
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """Hierarchical furniture category using a self-referencing parent foreign key."""

    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    parent_category = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="subcategories",
    )
    image = models.ImageField(upload_to="categories/", null=True, blank=True)
    slug = models.SlugField(max_length=140, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["parent_category", "name"],
                name="uniq_category_name_per_parent",
            )
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = (
                slugify(f"{self.parent_category.name}-{self.name}")
                if self.parent_category
                else slugify(self.name)
            ) or "category"
            candidate = base[:140]
            counter = 2
            while Category.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                suffix = f"-{counter}"
                candidate = f"{base[: 140 - len(suffix)]}{suffix}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        if self.parent_category:
            return f"{self.parent_category.name} : {self.name}"
        return self.name


class Product(models.Model):
    """Ready-made furniture product record."""

    class SalesType(models.TextChoices):
        READY_MADE = "READY_MADE", "Ready-Made"

    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )
    description = models.TextField(blank=True)
    slug = models.SlugField(max_length=220, unique=True)
    product_code = models.CharField(max_length=60, unique=True)
    sales_type = models.CharField(
        max_length=20, choices=SalesType.choices, default=SalesType.READY_MADE
    )
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.name}-{self.product_code}") or slugify(self.product_code) or "product"
            candidate = base[:220]
            counter = 2
            while Product.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                suffix = f"-{counter}"
                candidate = f"{base[: 220 - len(suffix)]}{suffix}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.product_code})"


class ProductAttribute(models.Model):
    """Dynamic attribute definition scoped to a product (e.g., Size, Color, Doors, Shape)."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="attributes"
    )
    name = models.CharField(max_length=80)
    is_required = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "name"], name="uniq_attribute_per_product"
            )
        ]

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class AttributeValue(models.Model):
    """Allowed value for a ProductAttribute (e.g., Large, Grey, 3-door)."""

    attribute = models.ForeignKey(
        ProductAttribute, on_delete=models.CASCADE, related_name="values"
    )
    value = models.CharField(max_length=80)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["attribute", "value"], name="uniq_value_per_attribute"
            )
        ]

    def __str__(self):
        return f"{self.attribute.name}: {self.value}"


class ProductVariant(models.Model):
    """Sellable SKU representing a concrete attribute combination of a product."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="variants"
    )
    sku = models.CharField(max_length=80, unique=True)
    selling_price = models.DecimalField(max_digits=14, decimal_places=2)
    width = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    height = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    depth = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(selling_price__gte=Decimal("0.00")),
                name="chk_variant_price_non_negative",
            )
        ]

    def __str__(self):
        label = self.variant_label
        return f"{self.product.name} [{label}] ({self.sku})" if label else f"{self.product.name} ({self.sku})"

    @property
    def variant_label(self):
        parts = [
            vav.attribute_value.value
            for vav in self.attribute_values.select_related("attribute_value__attribute").all()
        ]
        return " · ".join(parts)


class VariantAttributeValue(models.Model):
    """Join table linking a ProductVariant to its AttributeValues."""

    variant = models.ForeignKey(
        ProductVariant, on_delete=models.CASCADE, related_name="attribute_values"
    )
    attribute_value = models.ForeignKey(
        AttributeValue, on_delete=models.PROTECT, related_name="variant_links"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["variant", "attribute_value"],
                name="uniq_variant_attribute_value",
            )
        ]

    def __str__(self):
        return f"{self.variant.sku} -> {self.attribute_value}"


class ProductImage(models.Model):
    """Product gallery image, optionally scoped to a specific variant."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images"
    )
    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="images",
    )
    image = models.ImageField(upload_to="products/")
    is_primary = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        return f"Image #{self.id} for {self.product.name}"


class StoredMediaFile(models.Model):
    """Persistent binary media store so uploaded photos survive ephemeral container deploys."""

    name = models.CharField(max_length=500, unique=True)
    content = models.BinaryField()
    content_type = models.CharField(max_length=120, default="application/octet-stream")
    size = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.name} ({self.size} bytes)"
