from django.contrib import admin
from .models import DeliveryArea, DeliveryAssignment

# Register your models here.

@admin.register(DeliveryArea)
class DeliveryAreaAdmin(admin.ModelAdmin):
    list_display = ("name", "delivery_fee", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(DeliveryAssignment)
class DeliveryAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        "order",
        "assigned_to",
        "status",
        "assigned_at",
        "delivered_at",
    )

    list_filter = ("status", "assigned_at")

    search_fields = (
        "order__order_number",
        "assigned_to__email",
    )