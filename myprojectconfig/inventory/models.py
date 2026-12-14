from django.db import models
from django.conf import settings
from products.models import ProductSize
import uuid
from django.utils import timezone

class Ingredient(models.Model):

    class Unit(models.TextChoices):
        KG = "KG", "Kilograms"
        GRAM = "GRAM", "Grams"
        LITRE = "LITRE", "Litres"
        ML = "ML", "Millilitres"
        PIECES = "PIECES", "Pieces"

    name = models.CharField(max_length=150, unique=True)
    unit = models.CharField(
        max_length=20,
        choices=Unit.choices
    )
    current_stock = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0
    )
    reorder_level = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.current_stock} {self.unit})"

    @property
    def is_low_stock(self):
        return self.current_stock <= self.reorder_level


class IngredientStockMovement(models.Model):

    class MovementType(models.TextChoices):
        PURCHASE = "PURCHASE", "Stock Purchase"
        ADJUSTMENT = "ADJUSTMENT", "Stock Adjustment"
        PRODUCTION = "PRODUCTION", "Production Usage"
        WASTE = "WASTE", "Wastage"

    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="stock_movements"
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    note = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ingredient.name} - {self.movement_type}"


class ProductStock(models.Model):

    product_size = models.OneToOneField(
        ProductSize,
        on_delete=models.PROTECT,
        related_name="inventory"
    )

    quantity = models.PositiveIntegerField(default=0)

    reorder_level = models.PositiveIntegerField(default=5)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.product_size} - {self.quantity} units"

    @property
    def is_low_stock(self):
        return self.quantity <= self.reorder_level


class ProductStockMovement(models.Model):

    class MovementType(models.TextChoices):
        PRODUCTION = "PRODUCTION", "New Production"
        SALE = "SALE", "Sale"
        ADJUSTMENT = "ADJUSTMENT", "Stock Adjustment"
        WASTE = "WASTE", "Wastage"
        RETURN = "RETURN", "Cancelled Order Restock"

    product_stock = models.ForeignKey(
        ProductStock,
        on_delete=models.PROTECT,
        related_name="stock_movements"
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices,
    )

    quantity = models.PositiveIntegerField()

    note = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    order = models.ForeignKey(
    "orders.Order",
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="stock_movements"
    )

    sale = models.ForeignKey(
    "pos.Sale",
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="stock_movements"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product_stock} - {self.movement_type}"

class Recipe(models.Model):
    product_size = models.OneToOneField(
        ProductSize,
        on_delete=models.PROTECT,
        related_name="recipe"
    )

    name = models.CharField(max_length=150)

    output_quantity = models.PositiveIntegerField(
        help_text="Number of finished units produced by this recipe."
    )

    preparation_instructions = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.product_size}"


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(
       Recipe,
        on_delete=models.CASCADE,
        related_name="ingredients"
    )

    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="recipes"
    )

    quantity_required = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        help_text="Quantity required to produce the recipe output quantity."
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["recipe", "ingredient"],
                name="unique_ingredient_per_recipe"
            )
        ]

    def __str__(self):
        return f"{self.ingredient.name} - {self.quantity_required}"


class ProductionBatch(models.Model):

    class Status(models.TextChoices):
        COMPLETED = "COMPLETED", "Completed"
        EXPIRED = "EXPIRED", "Expired"
        DISCARDED = "DISCARDED", "Discarded"

    batch_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False
    )

    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.PROTECT,
        related_name="production_batches"
    )

    product_stock = models.ForeignKey(
        ProductStock,
        on_delete=models.PROTECT,
        related_name="production_batches"
    )

    quantity_produced = models.PositiveIntegerField()

    production_date = models.DateField(default=timezone.localdate)

    expiry_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.COMPLETED
    )

    produced_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.batch_number:
            self.batch_number = f"JF-BATCH-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.batch_number

    class Meta:
        ordering = ["-production_date"]
class Supplier(models.Model):

    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class IngredientPurchase(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        RECEIVED = "RECEIVED", "Received"
        CANCELLED = "CANCELLED", "Cancelled"

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchases"
    )

    reference_number = models.CharField(
        max_length=50,
        unique=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    purchase_date = models.DateField(default=timezone.localdate)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.reference_number

class IngredientPurchaseItem(models.Model):

    purchase = models.ForeignKey(
        IngredientPurchase,
        on_delete=models.CASCADE,
        related_name="items"
    )

    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="purchase_items"
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    line_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    def save(self, *args, **kwargs):
        self.line_total = self.quantity * self.unit_cost
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ingredient.name} - {self.quantity}"

class IngredientBatch(models.Model):

    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="batches"
    )

    purchase_item = models.ForeignKey(
        IngredientPurchaseItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches"
    )

    batch_number = models.CharField(max_length=80)

    quantity_received = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    remaining_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    expiry_date = models.DateField(null=True, blank=True)

    received_at = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(blank=True)

    @property
    def is_expired(self):
        return (
            self.expiry_date is not None
            and self.expiry_date < timezone.localdate()
        )

    @property
    def is_depleted(self):
        return self.remaining_quantity <= 0

    def __str__(self):
        return f"{self.ingredient.name} - {self.batch_number}"

    class Meta:
        ordering = ["expiry_date", "received_at"]

class IngredientWastage(models.Model):

    class Reason(models.TextChoices):
        SPOILAGE = "SPOILAGE", "Spoilage"
        EXPIRY = "EXPIRY", "Expired"
        DAMAGE = "DAMAGE", "Physical Damage"
        CONTAMINATION = "CONTAMINATION", "Contamination"
        PRODUCTION = "PRODUCTION", "Production Loss"
        OTHER = "OTHER", "Other"

    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="wastage_records"
    )

    batch = models.ForeignKey(
        IngredientBatch,
        on_delete=models.PROTECT,
        related_name="wastage_records"
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3
    )

    reason = models.CharField(
        max_length=20,
        choices=Reason.choices
    )

    notes = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ingredient.name} - {self.quantity} wasted"

    class Meta:
        ordering = ["-created_at"]

class FinishedProductWastage(models.Model):

    class Reason(models.TextChoices):
        EXPIRY = "EXPIRY", "Expired"
        SPOILAGE = "SPOILAGE", "Spoilage"
        DAMAGE = "DAMAGE", "Damaged"
        CONTAMINATION = "CONTAMINATION", "Contamination"
        QUALITY = "QUALITY", "Quality Issues"
        OTHER = "OTHER", "Other"

    production_batch = models.ForeignKey(
        ProductionBatch,
        on_delete=models.PROTECT,
        related_name="wastage_records"
    )

    product_stock = models.ForeignKey(
        ProductStock,
        on_delete=models.PROTECT,
        related_name="wastage_records"
    )

    quantity = models.PositiveIntegerField()

    reason = models.CharField(
        max_length=20,
        choices=Reason.choices
    )

    notes = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.production_batch} - "
            f"{self.quantity} units wasted"
        )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Finished Product Wastage"
        verbose_name_plural = "Finished Product Wastage Records"