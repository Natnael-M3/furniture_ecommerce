from django.core.management.base import BaseCommand

from apps.catalog.defaults import ensure_default_categories


class Command(BaseCommand):
    help = "Idempotently seed default top-level furniture categories and child furniture types."

    def handle(self, *args, **options):
        created_count, cat_map = ensure_default_categories()
        self.stdout.write(
            self.style.SUCCESS(
                f"Default furniture categories verified ({created_count} created, {len(cat_map)} in hierarchy)."
            )
        )
