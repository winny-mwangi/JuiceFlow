from django.utils import timezone
from django.contrib.auth import get_user_model

from notifications.models import Notification

from .models import Ingredient, ProductStock, IngredientBatch, ProductionBatch


User = get_user_model()


def send_inventory_alert(recipient, title, message):
    """
    Avoid creating the same alert repeatedly on the same day.
    """

    today = timezone.localdate()

    already_exists = Notification.objects.filter(
        recipient=recipient,
        type="INVENTORY",
        title=title,
        created_at__date=today,
    ).exists()

    if already_exists:
        return False

    Notification.objects.create(
        recipient=recipient,
        type="INVENTORY",
        title=title,
        message=message,
    )

    return True


def get_inventory_managers():
    return User.objects.filter(
        role__in=["ADMIN", "MANAGER"],
        is_active=True,
    )


def generate_inventory_alerts():
    alerts_created = 0
    today = timezone.localdate()

    managers = get_inventory_managers()

    # 1. Low ingredient stock
    for ingredient in Ingredient.objects.all():

        if ingredient.current_stock <= ingredient.reorder_level:

            title = f"Low Ingredient Stock: {ingredient.name}"

            message = (
                f"{ingredient.name} has {ingredient.current_stock} "
                f"{ingredient.unit} remaining. "
                f"Reorder level: {ingredient.reorder_level}."
            )

            for manager in managers:
                if send_inventory_alert(manager, title, message):
                    alerts_created += 1

    # 2. Low finished product stock
    for stock in ProductStock.objects.select_related(
        "product_size",
        "product_size__product",
    ):

        if stock.quantity <= stock.reorder_level:

            product = stock.product_size.product

            title = f"Low Finished Stock: {product.name}"

            message = (
                f"{product.name} has {stock.quantity} units remaining. "
                f"Reorder level: {stock.reorder_level}."
            )

            for manager in managers:
                if send_inventory_alert(manager, title, message):
                    alerts_created += 1

    # 3. Ingredient expiry alerts
    ingredient_batches = IngredientBatch.objects.filter(
        remaining_quantity__gt=0,
    ).filter(
        expiry_date__isnull=False,
    )

    for batch in ingredient_batches:

        days_remaining = (batch.expiry_date - today).days

        if days_remaining <= 7:

            if days_remaining < 0:
                title = f"Expired Ingredient: {batch.ingredient.name}"
                message = (
                    f"Ingredient batch {batch.batch_number} "
                    f"of {batch.ingredient.name} expired "
                    f"{abs(days_remaining)} days ago."
                )
            else:
                title = f"Ingredient Expiring: {batch.ingredient.name}"
                message = (
                    f"Ingredient batch {batch.batch_number} "
                    f"of {batch.ingredient.name} expires in "
                    f"{days_remaining} days."
                )

            for manager in managers:
                if send_inventory_alert(manager, title, message):
                    alerts_created += 1

    # 4. Finished juice expiry alerts
    finished_batches = ProductionBatch.objects.filter(
        expiry_date__isnull=False,
    ).select_related(
        "recipe",
        "product_stock",
        "product_stock__product_size",
        "product_stock__product_size__product",
    )

    for batch in finished_batches:

        days_remaining = (batch.expiry_date - today).days

        if days_remaining <= 7:

            product = batch.product_stock.product_size.product

            if days_remaining < 0:
                title = f"Expired Finished Juice: {product.name}"
                message = (
                    f"A production batch of {product.name} "
                    f"expired {abs(days_remaining)} days ago."
                )
            else:
                title = f"Finished Juice Expiring: {product.name}"
                message = (
                    f"A production batch of {product.name} "
                    f"expires in {days_remaining} days."
                )

            for manager in managers:
                if send_inventory_alert(manager, title, message):
                    alerts_created += 1

    return alerts_created