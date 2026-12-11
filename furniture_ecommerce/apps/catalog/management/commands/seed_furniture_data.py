from datetime import date
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import (
    AttributeValue,
    Category,
    Product,
    ProductAttribute,
    ProductVariant,
    VariantAttributeValue,
)
from apps.custom_furniture.models import CustomDesign, DesignArt
from apps.finance.models import ExpenseCategory, OperatingExpense
from apps.inventory.models import Inventory, RawMaterial, StockMovement
from apps.inventory.services import receive_stock_with_weighted_avg
from apps.purchasing.models import Supplier


class Command(BaseCommand):
    help = "Seed initial furniture categories, sample ready-made products, custom designs, and expenses."

    @transaction.atomic
    def handle(self, *args, **options):
        # Note: Admin/superuser accounts are created explicitly via `manage.py createsuperuser`.
        hierarchy = {
            "Seating": [
                "Sofas",
                "Sectionals",
                "Loveseats",
                "Armchairs",
                "Recliners",
                "Dining Chairs",
                "Bar Stools",
                "Benches",
                "Ottomans",
            ],
            "Tables & Surfaces": [
                "Dining Tables",
                "Coffee Tables",
                "End Tables",
                "Console Tables",
                "Desks",
                "Nightstands",
                "Workbenches",
            ],
            "Storage": [
                "Wardrobes",
                "Dressers",
                "Chests of Drawers",
                "Bookcases",
                "Cabinets",
                "Sideboards",
                "Credenzas",
                "Shelving",
                "Shoe Racks",
            ],
            "Sleeping": [
                "Bed Frames",
                "Mattresses",
                "Bunk Beds",
                "Daybeds",
                "Futons",
                "Sleeper Sofas",
                "Cribs",
            ],
            "Utility & Accent": [
                "Coat Racks",
                "Umbrella Stands",
                "Room Dividers",
                "Plant Stands",
                "Media Consoles",
                "Mirrors",
            ],
            "Office & Workspace": [
                "Office Desks",
                "Ergonomic Chairs",
                "Conference Tables",
                "Filing Cabinets",
            ],
            "Outdoor & Patio": [
                "Patio Sofas",
                "Garden Benches",
                "Outdoor Dining Sets",
            ],
        }
        cat_map = {}
        for parent_name, children in hierarchy.items():
            parent, _ = Category.objects.get_or_create(
                name=parent_name, parent_category=None
            )
            cat_map[parent_name] = parent
            for child_name in children:
                child, _ = Category.objects.get_or_create(
                    name=child_name, parent_category=parent
                )
                cat_map[child_name] = child

        # Sample Product 1: Grey Sofa
        sofa, created = Product.objects.get_or_create(
            product_code="SOFA-GRY-01",
            defaults={
                "name": "Addis Comfort Sofa",
                "category": cat_map["Sofas"],
                "description": "Handcrafted hardwood-frame living room sofa with stain-resistant upholstery.",
                "is_featured": True,
            },
        )
        if created:
            size_attr = ProductAttribute.objects.create(product=sofa, name="Size")
            color_attr = ProductAttribute.objects.create(product=sofa, name="Color")
            s_lg = AttributeValue.objects.create(attribute=size_attr, value="Large")
            s_sm = AttributeValue.objects.create(attribute=size_attr, value="Small")
            c_grey = AttributeValue.objects.create(attribute=color_attr, value="Grey")
            c_brown = AttributeValue.objects.create(attribute=color_attr, value="Brown")

            v_lg_grey = ProductVariant.objects.create(
                product=sofa, sku="SOFA-LG-GRY", selling_price=Decimal("48000.00")
            )
            VariantAttributeValue.objects.create(variant=v_lg_grey, attribute_value=s_lg)
            VariantAttributeValue.objects.create(variant=v_lg_grey, attribute_value=c_grey)
            receive_stock_with_weighted_avg(
                variant_id=v_lg_grey.id,
                quantity=10,
                unit_cost=Decimal("30000.00"),
                movement_type=StockMovement.MovementType.PRODUCTION,
                reference="SEED-BATCH-01",
            )

            v_sm_brn = ProductVariant.objects.create(
                product=sofa, sku="SOFA-SM-BRN", selling_price=Decimal("34000.00")
            )
            VariantAttributeValue.objects.create(variant=v_sm_brn, attribute_value=s_sm)
            VariantAttributeValue.objects.create(variant=v_sm_brn, attribute_value=c_brown)
            receive_stock_with_weighted_avg(
                variant_id=v_sm_brn.id,
                quantity=5,
                unit_cost=Decimal("22000.00"),
                movement_type=StockMovement.MovementType.PRODUCTION,
                reference="SEED-BATCH-02",
            )

        # Sample Product 2: Queen Bed Frame (starts out of stock to showcase Out of Stock + Notify)
        bed, bed_created = Product.objects.get_or_create(
            product_code="BED-WAL-01",
            defaults={
                "name": "Wanza Classic Bed Frame",
                "category": cat_map["Bed Frames"],
                "description": "Solid Ethiopian Wanza timber bed frame with slatted support.",
                "is_featured": True,
            },
        )
        if bed_created:
            b_size = ProductAttribute.objects.create(product=bed, name="Size")
            v_queen = AttributeValue.objects.create(attribute=b_size, value="Queen")
            v_bed_q = ProductVariant.objects.create(
                product=bed, sku="BED-QN-WAN", selling_price=Decimal("42000.00")
            )
            VariantAttributeValue.objects.create(variant=v_bed_q, attribute_value=v_queen)
            Inventory.objects.get_or_create(variant=v_bed_q)

        # Custom Design Gallery Samples
        CustomDesign.objects.get_or_create(
            name="L-Shaped Modern Sectional",
            defaults={
                "category": cat_map["Sectionals"],
                "description": "Custom-built L-shaped sectional tailored to your living room dimensions.",
                "reference_url": "https://example.com/designs/l-shaped-sectional",
            },
        )
        CustomDesign.objects.get_or_create(
            name="Epoxy River Dining Table",
            defaults={
                "category": cat_map["Dining Tables"],
                "description": "Live-edge hardwood and resin dining table made to order.",
                "reference_url": "https://example.com/designs/epoxy-dining",
            },
        )
        CustomDesign.objects.get_or_create(
            name="Floor-to-Ceiling Sliding Wardrobe",
            defaults={
                "category": cat_map["Wardrobes"],
                "description": "Bespoke MDF and oak-veneer wardrobe with custom shelving.",
            },
        )

        Supplier.objects.get_or_create(
            name="Bole Timber & Hardware",
            defaults={"contact_person": "Dawit Tadesse", "phone": "+251911223344", "address": "Addis Ababa"},
        )

        # Sample Raw Materials for Workshop Inventory
        materials_seed = [
            ("Wanza Hardwood Plank", "MAT-WANZA-01", "pcs", Decimal("45.00"), Decimal("10.00"), Decimal("1850.00")),
            ("MDF 18mm Board", "MAT-MDF-18", "pcs", Decimal("30.00"), Decimal("8.00"), Decimal("2400.00")),
            ("High-Density Foam Block", "MAT-FOAM-HD", "pcs", Decimal("18.00"), Decimal("5.00"), Decimal("3100.00")),
            ("Velvet Upholstery Fabric", "MAT-VELVET-01", "meters", Decimal("65.00"), Decimal("15.00"), Decimal("950.00")),
        ]
        for m_name, m_sku, m_unit, m_qty, m_reorder, m_cost in materials_seed:
            RawMaterial.objects.get_or_create(
                sku=m_sku,
                defaults={
                    "name": m_name,
                    "unit": m_unit,
                    "quantity_on_hand": m_qty,
                    "reorder_level": m_reorder,
                    "unit_cost": m_cost,
                },
            )

        # Sample International Design Arts
        DesignArt.objects.get_or_create(
            title="Milanese Curved Bouclé Sofa",
            defaults={
                "origin_country": "Italy",
                "category": cat_map["Sofas"],
                "description": "Inspired by Milan contemporary living rooms with sculpted rounded backrest.",
                "estimated_price": Decimal("92000.00"),
                "lead_time_days": 21,
            },
        )
        DesignArt.objects.get_or_create(
            title="Istanbul Royal Walnut Dining Set",
            defaults={
                "origin_country": "Turkey",
                "category": cat_map["Dining Tables"],
                "description": "Turkish luxury fluted walnut base dining table with 6 upholstered chairs.",
                "estimated_price": Decimal("115000.00"),
                "lead_time_days": 28,
            },
        )
        DesignArt.objects.get_or_create(
            title="Kyoto Low-Profile Oak Platform Bed",
            defaults={
                "origin_country": "Japan",
                "category": cat_map["Bed Frames"],
                "description": "Minimalist Japanese joinery solid oak bed frame with integrated side ledges.",
                "estimated_price": Decimal("68000.00"),
                "lead_time_days": 18,
            },
        )

        # Operating Expenses (Monthly Rent & Utilities)
        today = date.today()
        month_start = today.replace(day=1)
        expenses = [
            ("Showroom Rent", "Monthly showroom lease", Decimal("15000.00")),
            ("Workshop Rent", "Monthly manufacturing workshop lease", Decimal("20000.00")),
            ("Utilities", "Monthly electricity & internet", Decimal("4000.00")),
        ]
        for cat_name, desc, amt in expenses:
            ec, _ = ExpenseCategory.objects.get_or_create(name=cat_name)
            OperatingExpense.objects.get_or_create(
                category=ec,
                description=desc,
                defaults={
                    "amount": amt,
                    "expense_date": month_start,
                    "frequency": OperatingExpense.Frequency.MONTHLY,
                    "start_date": month_start,
                },
            )

        self.stdout.write(self.style.SUCCESS("Seeded furniture categories, products, designs, and expenses."))
