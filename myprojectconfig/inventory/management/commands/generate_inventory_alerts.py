from django.core.management.base import BaseCommand

from inventory.inventory_alert_services import generate_inventory_alerts


class Command(BaseCommand):

    help = "Generate daily inventory notifications."

    def handle(self, *args, **options):

        count = generate_inventory_alerts()

        self.stdout.write(
            self.style.SUCCESS(
                f"Inventory alert process completed. "
                f"{count} notifications created."
            )
        )
