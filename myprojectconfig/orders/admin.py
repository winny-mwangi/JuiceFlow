from django.contrib import admin
from .models import Order, OrderItem, OrderStatusHistory

# Register your models here.
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ("previous_status", "new_status", "note", "changed_by", "changed_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "order_number",
        "customer",
        "total_amount",
        "payment_method",
        "payment_status",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "payment_method",
        "payment_status",
        "fulfilment_method",
        "created_at",
    )

    search_fields = (
        "order_number",
        "customer__email",
        "customer_name",
        "phone_number",
    )

    readonly_fields = ("order_number", "created_at", "updated_at")

    inlines = [OrderItemInline, OrderStatusHistoryInline]


admin.site.register(OrderItem)
admin.site.register(OrderStatusHistory)
