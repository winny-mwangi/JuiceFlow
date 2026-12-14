from django.contrib import admin
from .models import Sale, SaleItem

# Register your models here.

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ("line_total",)


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = (
        "sale_number",
        "cashier",
        "payment_method",
        "payment_status",
        "total_amount",
        "created_at",
    )

    list_filter = (
        "payment_method",
        "payment_status",
        "created_at",
    )

    search_fields = (
        "sale_number",
        "cashier__email",
    )

    inlines = [SaleItemInline]