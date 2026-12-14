from django.db import IntegrityError, transaction

from apps.catalog.models import Category

DEFAULT_CATEGORY_HIERARCHY = {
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


def ensure_default_categories():
    """Idempotently create default parent categories and child furniture types."""
    created_count = 0
    cat_map = {}

    for parent_name, children in DEFAULT_CATEGORY_HIERARCHY.items():
        parent = Category.objects.filter(
            parent_category__isnull=True, name__iexact=parent_name
        ).first()
        if parent is None:
            try:
                with transaction.atomic():
                    parent = Category.objects.create(
                        name=parent_name, parent_category=None, is_active=True
                    )
                    created_count += 1
            except IntegrityError:
                parent = Category.objects.get(
                    parent_category__isnull=True, name__iexact=parent_name
                )
        cat_map[parent_name] = parent

        for child_name in children:
            child = Category.objects.filter(
                parent_category=parent, name__iexact=child_name
            ).first()
            if child is None:
                try:
                    with transaction.atomic():
                        child = Category.objects.create(
                            name=child_name, parent_category=parent, is_active=True
                        )
                        created_count += 1
                except IntegrityError:
                    child = Category.objects.get(
                        parent_category=parent, name__iexact=child_name
                    )
            cat_map[child_name] = child

    return created_count, cat_map
