from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.db import transaction

from orders.models import Order
from delivery.models import DeliveryAssignment

from .services import create_notification, notify_staff


@receiver(pre_save, sender=Order)
def remember_previous_order_status(sender, instance, **kwargs):
    if instance.pk:
        instance._previous_status = (
            Order.objects.filter(pk=instance.pk)
            .values_list("status", flat=True)
            .first()
        )
    else:
        instance._previous_status = None


@receiver(post_save, sender=Order)
def order_notifications(sender, instance, created, **kwargs):

    if created:

        def send_new_order_notifications():
            create_notification(
                recipient=instance.customer,
                title="Order Received",
                message=(
                    f"Your order {instance.order_number} "
                    "has been received successfully."
                ),
                notification_type="ORDER",
                related_order=instance
            )

            notify_staff(
                title="New Customer Order",
                message=(
                    f"New order {instance.order_number} "
                    f"has been placed. Total: KES {instance.total_amount}."
                ),
                notification_type="ORDER",
                related_order=instance
            )

        transaction.on_commit(send_new_order_notifications)

    else:
        previous_status = getattr(instance, "_previous_status", None)

        if previous_status and previous_status != instance.status:

            def send_status_notification():
                create_notification(
                    recipient=instance.customer,
                    title="Order Status Updated",
                    message=(
                        f"Your order {instance.order_number} "
                        f"has changed from {previous_status} "
                        f"to {instance.status}."
                    ),
                    notification_type="ORDER",
                    related_order=instance
                )

            transaction.on_commit(send_status_notification)


@receiver(post_save, sender=DeliveryAssignment)
def delivery_assignment_notification(sender, instance, created, **kwargs):

    if created:

        def send_assignment_notification():
            create_notification(
                recipient=instance.assigned_to,
                title="New Delivery Assignment",
                message=(
                    f"You have been assigned delivery for order "
                    f"{instance.order.order_number}."
                ),
                notification_type="DELIVERY",
                related_order=instance.order
            )

        transaction.on_commit(send_assignment_notification)