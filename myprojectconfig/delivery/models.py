from decimal import Decimal

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from orders.models import Order

# Create your models here.

class DeliveryArea(models.Model):
    name = models.CharField(max_length=100, unique=True)
    delivery_fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        default=None,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text=(
            "Delivery fee in KES from the JuiceFlow shop in "
            "Mombasa, Mwembe Tayari."
        ),
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class DeliveryAssignment(models.Model):

    class Status(models.TextChoices):
        ASSIGNED = "ASSIGNED", "Assigned"
        PICKED_UP = "PICKED_UP", "Picked Up"
        DELIVERED = "DELIVERED", "Delivered"
        FAILED = "FAILED", "Failed"

    order = models.OneToOneField(
        Order,
        on_delete=models.PROTECT,
        related_name="delivery_assignment"
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="delivery_assignments"
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_delivery_assignments"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ASSIGNED
    )

    delivery_notes = models.TextField(blank=True)

    assigned_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.order.order_number} - {self.assigned_to.email}"

    class Meta:
        ordering = ["-assigned_at"]