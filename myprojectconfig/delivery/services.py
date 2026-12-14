from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import DeliveryAssignment
from orders.models import Order, OrderStatusHistory


@transaction.atomic
def update_delivery_status(assignment_id, new_status, user):

    assignment = (
        DeliveryAssignment.objects
        .select_for_update()
        .select_related("order")
        .get(pk=assignment_id)
    )

    order = Order.objects.select_for_update().get(
        pk=assignment.order_id
    )

    if assignment.assigned_to_id != user.id:
        if not user.is_superuser and user.role not in ["ADMIN", "MANAGER"]:
            raise ValidationError("You cannot update this delivery.")

    if assignment.status in [
        DeliveryAssignment.Status.DELIVERED,
        DeliveryAssignment.Status.FAILED,
    ]:
        raise ValidationError("This delivery is already closed.")

    allowed_transitions = {
        DeliveryAssignment.Status.ASSIGNED: [
            DeliveryAssignment.Status.PICKED_UP,
            DeliveryAssignment.Status.FAILED,
        ],
        DeliveryAssignment.Status.PICKED_UP: [
            DeliveryAssignment.Status.DELIVERED,
            DeliveryAssignment.Status.FAILED,
        ],
    }

    if new_status not in allowed_transitions.get(assignment.status, []):
        raise ValidationError("Invalid delivery status transition.")

    previous_order_status = order.status

    if new_status == DeliveryAssignment.Status.PICKED_UP:
        order.status = Order.Status.OUT_FOR_DELIVERY

    elif new_status == DeliveryAssignment.Status.DELIVERED:
        order.status = Order.Status.COMPLETED
        assignment.delivered_at = timezone.now()

    elif new_status == DeliveryAssignment.Status.FAILED:
        order.status = Order.Status.READY

    assignment.status = new_status
    assignment.save()

    if order.status != previous_order_status:
        order.save(update_fields=["status", "updated_at"])

        OrderStatusHistory.objects.create(
            order=order,
            previous_status=previous_order_status,
            new_status=order.status,
            note=f"Delivery status updated to {assignment.get_status_display()}",
            changed_by=user,
        )

    return assignment