from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date
from .models import Recipe, RecipeIngredient, ProductionBatch, Ingredient, IngredientStockMovement, ProductStock, ProductStockMovement 

from .models import (
    Ingredient,
    IngredientStockMovement,
    ProductStock,
    ProductStockMovement,
)
from .fefo_services import consume_ingredient_fefo


@transaction.atomic
def receive_ingredient(ingredient_id, quantity, user=None, note=""):
    """Increase ingredient stock after a purchase."""

    quantity = Decimal(str(quantity))

    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    ingredient = Ingredient.objects.select_for_update().get(
        id=ingredient_id
    )

    ingredient.current_stock += quantity
    ingredient.save(update_fields=["current_stock", "updated_at"])

    IngredientStockMovement.objects.create(
        ingredient=ingredient,
        movement_type=IngredientStockMovement.MovementType.PURCHASE,
        quantity=quantity,
        recorded_by=user,
        note=note,
    )

    return ingredient


@transaction.atomic
def consume_ingredient(
    ingredient_id, quantity, user=None, note="", movement_type=None
):
    """Deduct ingredients used in production or recorded as waste."""

    quantity = Decimal(str(quantity))

    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    ingredient = Ingredient.objects.select_for_update().get(
        id=ingredient_id
    )

    if movement_type is None:
        movement_type = IngredientStockMovement.MovementType.PRODUCTION

    if movement_type not in [
        IngredientStockMovement.MovementType.PRODUCTION,
        IngredientStockMovement.MovementType.WASTE,
    ]:
        raise ValidationError("Invalid ingredient consumption type.")

    if ingredient.current_stock < quantity:
        raise ValidationError(
            f"Insufficient {ingredient.name} stock. "
            f"Available: {ingredient.current_stock} {ingredient.unit}."
        )

    ingredient.current_stock -= quantity
    ingredient.save(update_fields=["current_stock", "updated_at"])

    IngredientStockMovement.objects.create(
        ingredient=ingredient,
        movement_type=movement_type,
        quantity=quantity,
        recorded_by=user,
        note=note,
    )

    return ingredient


@transaction.atomic
def produce_finished_stock(
    product_stock_id, quantity, user=None, note=""
):
    """Increase finished juice stock after production."""

    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    product_stock = ProductStock.objects.select_for_update().get(
        id=product_stock_id
    )

    product_stock.quantity += quantity
    product_stock.save(update_fields=["quantity", "updated_at"])

    ProductStockMovement.objects.create(
        product_stock=product_stock,
        movement_type=ProductStockMovement.MovementType.PRODUCTION,
        quantity=quantity,
        recorded_by=user,
        note=note,
    )

    return product_stock


@transaction.atomic
def deduct_finished_stock(
    product_stock_id, quantity, user=None, note="", movement_type=None
):
    """Deduct finished juice stock after a sale or wastage."""

    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    product_stock = ProductStock.objects.select_for_update().get(
        id=product_stock_id
    )

    if movement_type is None:
        movement_type = ProductStockMovement.MovementType.SALE

    if movement_type not in [
        ProductStockMovement.MovementType.SALE,
        ProductStockMovement.MovementType.WASTE,
    ]:
        raise ValidationError("Invalid finished-stock deduction type.")

    if product_stock.quantity < quantity:
        raise ValidationError(
            f"Insufficient finished stock. "
            f"Available: {product_stock.quantity} units."
        )

    product_stock.quantity -= quantity
    product_stock.save(update_fields=["quantity", "updated_at"])

    ProductStockMovement.objects.create(
        product_stock=product_stock,
        movement_type=movement_type,
        quantity=quantity,
        recorded_by=user,
        note=note,
    )

    return product_stock

@transaction.atomic
def create_production_batch(
    recipe_id,
    product_stock_id,
    quantity,
    expiry_date,
    user=None,
    note=""
):
    """
    Produce finished juice using a selected recipe.

    Ingredient requirements are scaled according to
    the requested production quantity.
    """

    if quantity <= 0:
        raise ValidationError("Production quantity must be greater than zero.")

    if expiry_date < timezone.localdate():
        raise ValidationError("Expiry date cannot be in the past.")

    recipe = Recipe.objects.select_for_update().select_related(
        "product_size"
    ).get(
        id=recipe_id,
        is_active=True
    )

    if recipe.output_quantity <= 0:
        raise ValidationError("Recipe output quantity must be greater than zero.")

    product_stock = ProductStock.objects.select_for_update().select_related(
        "product_size"
    ).get(id=product_stock_id)

    if product_stock.product_size_id != recipe.product_size_id:
        raise ValidationError(
            "The selected finished product does not match this recipe."
        )

    recipe_ingredients = list(
        RecipeIngredient.objects.filter(
            recipe=recipe
        ).order_by("ingredient_id")
    )

    if not recipe_ingredients:
        raise ValidationError(
            "This recipe has no ingredients. Add ingredients before production."
        )

    production_factor = Decimal(quantity) / Decimal(recipe.output_quantity)

    required_ingredients = []

    for recipe_ingredient in recipe_ingredients:
        required_quantity = (
            recipe_ingredient.quantity_required * production_factor
        )

        required_ingredients.append((
            recipe_ingredient.ingredient_id,
            required_quantity
        ))

    ingredient_ids = [
        ingredient_id
        for ingredient_id, required_quantity in required_ingredients
    ]

    locked_ingredients = {
        ingredient.id: ingredient
        for ingredient in Ingredient.objects.select_for_update().filter(
            id__in=ingredient_ids
        ).order_by("id")
    }

    # Validate all ingredients before deducting anything.
    for ingredient_id, required_quantity in required_ingredients:
        ingredient = locked_ingredients[ingredient_id]

        if ingredient.current_stock < required_quantity:
            raise ValidationError(
                f"Insufficient {ingredient.name}. "
                f"Required: {required_quantity} {ingredient.unit}. "
                f"Available: {ingredient.current_stock} {ingredient.unit}."
            )

    # Consume ingredients using FEFO and record stock movements.
    for ingredient_id, required_quantity in required_ingredients:
        ingredient = locked_ingredients[ingredient_id]

        # Consume from the earliest-expiring ingredient batches.
        consumed_batches = consume_ingredient_fefo(
            ingredient=ingredient,
            quantity=required_quantity
        )

        # Record the overall ingredient consumption.
        batch_details = ", ".join(
            f"{record['batch']}: {record['quantity_consumed']}"
            for record in consumed_batches
        )

        IngredientStockMovement.objects.create(
            ingredient=ingredient,
            movement_type=IngredientStockMovement.MovementType.PRODUCTION,
            quantity=required_quantity,
            recorded_by=user,
            note=(
                f"Used to produce {quantity} units of {recipe.name}. "
                f"FEFO batches: {batch_details}. {note}"
            )
        )

    # Increase finished juice stock.
    product_stock.quantity += quantity

    product_stock.save(
        update_fields=["quantity", "updated_at"]
    )

    ProductStockMovement.objects.create(
        product_stock=product_stock,
        movement_type=ProductStockMovement.MovementType.PRODUCTION,
        quantity=quantity,
        recorded_by=user,
        note=f"Production of {recipe.name}. {note}"
    )

    # Create the production batch.
    batch = ProductionBatch.objects.create(
        recipe=recipe,
        product_stock=product_stock,
        quantity_produced=quantity,
        expiry_date=expiry_date,
        produced_by=user,
        notes=note
    )

    return batch
@transaction.atomic
def adjust_finished_stock(
    product_stock_id,
    quantity,
    direction,
    user=None,
    note=""
):
    """Manually increase or decrease finished product stock."""

    if quantity <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    if direction not in ["INCREASE", "WASTE"]:
        raise ValidationError("Invalid stock adjustment type.")

    product_stock = ProductStock.objects.select_for_update().get(
        id=product_stock_id
    )

    if direction == "INCREASE":
        product_stock.quantity += quantity
        movement_note = f"Manual stock increase: {note}"

    else:
        if product_stock.quantity < quantity:
            raise ValidationError(
                f"Insufficient stock. Available: "
                f"{product_stock.quantity} units."
            )

        product_stock.quantity -= quantity
        movement_note = f"Recorded wastage: {note}"

    product_stock.save(
        update_fields=["quantity", "updated_at"]
    )

    ProductStockMovement.objects.create(
        product_stock=product_stock,
        movement_type=(
            ProductStockMovement.MovementType.ADJUSTMENT
            if direction == "INCREASE"
            else ProductStockMovement.MovementType.WASTE
        ),
        quantity=quantity,
        recorded_by=user,
        note=movement_note
    )

    return product_stock

@transaction.atomic
def deduct_order_stock(order, user=None):
    """
    Deduct finished-product stock for a confirmed order.
    Prevents duplicate deductions.
    """

    from .models import ProductStock
    from .models import ProductStockMovement

    locked_order = type(order).objects.select_for_update().get(
        pk=order.pk
    )

    order_items = list(
        locked_order.items.select_related("product_size").all()
    )

    if not order_items:
        raise ValidationError("This order has no items.")

    if any(item.stock_restored for item in order_items):
        raise ValidationError(
            "This cancelled order has already had its stock restored."
        )

    items_to_deduct = [
        item for item in order_items
        if not item.stock_deducted
    ]

    if not items_to_deduct:
        return locked_order

    for item in items_to_deduct:
        if not item.product_size_id:
            raise ValidationError(
                f"Order item {item.product_name} has no linked product size. "
                "It cannot be processed automatically."
            )

    product_size_ids = [
        item.product_size_id for item in items_to_deduct
    ]

    stocks = ProductStock.objects.select_for_update().filter(
        product_size_id__in=product_size_ids
    ).order_by("id")

    stock_map = {
        stock.product_size_id: stock for stock in stocks
    }

    # Check every product before deducting anything.
    for item in items_to_deduct:
        stock = stock_map.get(item.product_size_id)

        if stock is None:
            raise ValidationError(
                f"No inventory record exists for {item.product_name}."
            )

        if stock.quantity < item.quantity:
            raise ValidationError(
                f"Insufficient stock for {item.product_name} "
                f"({item.product_size.get_size_display()}). "
                f"Available: {stock.quantity}; "
                f"required: {item.quantity}."
            )

    # Deduct stock and record movements.
    for item in items_to_deduct:
        stock = stock_map[item.product_size_id]

        stock.quantity -= item.quantity

        stock.save(
            update_fields=["quantity", "updated_at"]
        )

        ProductStockMovement.objects.create(
            product_stock=stock,
            order=locked_order,
            movement_type=ProductStockMovement.MovementType.SALE,
            quantity=item.quantity,
            recorded_by=user,
            note=f"Stock deducted for order {locked_order.order_number}."
        )

        item.stock_deducted = True
        item.save(update_fields=["stock_deducted"])

    return locked_order


@transaction.atomic
def restore_order_stock(order, user=None):
    """
    Restore finished-product stock when a deducted order is cancelled.
    Prevents duplicate restoration.
    """

    from .models import ProductStock
    from .models import ProductStockMovement

    locked_order = type(order).objects.select_for_update().get(
        pk=order.pk
    )

    order_items = list(
        locked_order.items.select_related("product_size").all()
    )

    items_to_restore = [
        item for item in order_items
        if item.stock_deducted and not item.stock_restored
    ]

    if not items_to_restore:
        return locked_order

    for item in items_to_restore:
        if not item.product_size_id:
            raise ValidationError(
                f"Cannot restore stock for {item.product_name}: "
                "its product size is missing."
            )

    product_size_ids = [
        item.product_size_id for item in items_to_restore
    ]

    stocks = ProductStock.objects.select_for_update().filter(
        product_size_id__in=product_size_ids
    ).order_by("id")

    stock_map = {
        stock.product_size_id: stock for stock in stocks
    }

    for item in items_to_restore:
        stock = stock_map.get(item.product_size_id)

        if stock is None:
            raise ValidationError(
                f"Cannot restore stock for {item.product_name}: "
                "its inventory record is missing."
            )

    for item in items_to_restore:
        stock = stock_map[item.product_size_id]

        stock.quantity += item.quantity

        stock.save(
            update_fields=["quantity", "updated_at"]
        )

        ProductStockMovement.objects.create(
            product_stock=stock,
            order=locked_order,
            movement_type=ProductStockMovement.MovementType.RETURN,
            quantity=item.quantity,
            recorded_by=user,
            note=f"Stock restored for cancelled order "
                 f"{locked_order.order_number}."
        )

        item.stock_restored = True
        item.save(update_fields=["stock_restored"])

    return locked_order