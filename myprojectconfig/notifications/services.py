from .models import Notification


def create_notification(
    recipient,
    title,
    message,
    notification_type="SYSTEM",
    related_order=None
):
    if not recipient:
        return None

    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        notification_type=notification_type,
        related_order=related_order
    )


def notify_staff(title, message, notification_type="SYSTEM",
                 related_order=None):

    from django.contrib.auth import get_user_model

    User = get_user_model()

    staff_members = User.objects.filter(
        is_active=True,
        role__in=["ADMIN", "MANAGER"]
    )

    notifications = []

    for staff_member in staff_members:
        notifications.append(
            Notification(
                recipient=staff_member,
                title=title,
                message=message,
                notification_type=notification_type,
                related_order=related_order
            )
        )

    return Notification.objects.bulk_create(notifications)

def check_ingredient_stock(ingredient):

    if ingredient.current_stock <= ingredient.reorder_level:

        notify_staff(
            title="Low Ingredient Stock",
            message=(
                f"{ingredient.name} is running low. "
                f"Current stock: {ingredient.current_stock} "
                f"{ingredient.unit}. "
                f"Reorder level: {ingredient.reorder_level}."
            ),
            notification_type="INVENTORY"
        )


def check_product_stock(product_stock):

    if product_stock.quantity <= product_stock.reorder_level:

        product_size = product_stock.product_size

        notify_staff(
            title="Low Finished Product Stock",
            message=(
                f"{product_size.product.name} "
                f"({product_size.size}) is running low. "
                f"Available quantity: {product_stock.quantity}."
            ),
            notification_type="INVENTORY"
        )