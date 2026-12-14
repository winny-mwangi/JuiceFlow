from django.contrib import admin
from .models import (
    Ingredient,
    IngredientBatch,
    IngredientPurchase,
    IngredientPurchaseItem,
    IngredientStockMovement,
    IngredientWastage,
    ProductStock,
    ProductStockMovement,
    ProductionBatch,
    Recipe,
    RecipeIngredient,
    Supplier,
)
from .models import FinishedProductWastage
admin.site.register(FinishedProductWastage)

# Register your models here.

@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "current_stock",
        "unit",
        "reorder_level",
        "is_active",
    )
    list_filter = ("unit", "is_active")
    search_fields = ("name",)


@admin.register(IngredientStockMovement)
class IngredientStockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "ingredient",
        "movement_type",
        "quantity",
        "recorded_by",
        "created_at",
    )
    list_filter = ("movement_type", "created_at")
    search_fields = ("ingredient__name",)


@admin.register(ProductStock)
class ProductStockAdmin(admin.ModelAdmin):
    list_display = (
        "product_size",
        "quantity",
        "reorder_level",
        "updated_at",
    )
    search_fields = ("product_size__product__name",)


@admin.register(ProductStockMovement)
class ProductStockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "product_stock",
        "movement_type",
        "quantity",
        "recorded_by",
        "created_at",
    )
    list_filter = ("movement_type", "created_at")

class IngredientPurchaseItemInline(admin.TabularInline):
    model = IngredientPurchaseItem
    extra = 1


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "contact_person", "phone", "email", "is_active")
    search_fields = ("name", "contact_person", "phone")
    list_filter = ("is_active",)


@admin.register(IngredientPurchase)
class IngredientPurchaseAdmin(admin.ModelAdmin):
    list_display = (
        "reference_number",
        "supplier",
        "purchase_date",
        "status",
        "total_amount"
    )

    list_filter = ("status", "purchase_date")
    search_fields = ("reference_number", "supplier__name")
    inlines = [IngredientPurchaseItemInline]


@admin.register(IngredientBatch)
class IngredientBatchAdmin(admin.ModelAdmin):
    list_display = (
        "batch_number",
        "ingredient",
        "quantity_received",
        "remaining_quantity",
        "expiry_date"
    )

    list_filter = ("expiry_date",)
    search_fields = ("batch_number", "ingredient__name")

@admin.register(IngredientWastage)
class IngredientWastageAdmin(admin.ModelAdmin):

    list_display = (
        "ingredient",
        "batch",
        "quantity",
        "reason",
        "recorded_by",
        "created_at"
    )

    list_filter = ("reason", "created_at")

    search_fields = (
        "ingredient__name",
        "batch__batch_number"
    )

    readonly_fields = ("created_at",)


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "product_size",
        "output_quantity",
        "is_active",
        "updated_at",
    )
    list_filter = ("is_active",)
    search_fields = ("name", "product_size__product__name")
    inlines = [RecipeIngredientInline]


@admin.register(ProductionBatch)
class ProductionBatchAdmin(admin.ModelAdmin):
    list_display = (
        "batch_number",
        "recipe",
        "product_stock",
        "quantity_produced",
        "production_date",
        "expiry_date",
        "status",
    )
    list_filter = ("status", "production_date", "expiry_date")
    search_fields = ("batch_number", "recipe__name")