from decimal import Decimal

from django.db import transaction
from django.core.exceptions import ValidationError

from .models import (
    Ingredient,
    IngredientBatch,
    IngredientWastage,
    IngredientStockMovement
)


@transaction.atomic
def record_ingredient_wastage(
    batch_id,
    quantity,
    reason,
    recorded_by=None,
    notes=""
):

    quantity = Decimal(str(quantity))

    if quantity <= 0:
        raise ValidationError(
            "Wastage quantity must be greater than zero."
        )

    # Lock the batch to prevent simultaneous stock deductions.
    batch = IngredientBatch.objects.select_for_update().get(
        pk=batch_id
    )

    # Lock the corresponding ingredient.
    ingredient = Ingredient.objects.select_for_update().get(
        pk=batch.ingredient_id
    )

    if batch.remaining_quantity < quantity:
        raise ValidationError(
            f"Insufficient batch quantity. "
            f"Available: {batch.remaining_quantity}."
        )

    if ingredient.current_stock < quantity:
        raise ValidationError(
            f"Insufficient recorded ingredient stock. "
            f"Available: {ingredient.current_stock}."
        )

    # Deduct from the individual batch.
    batch.remaining_quantity -= quantity

    batch.save(
        update_fields=["remaining_quantity"]
    )

    # Deduct from total ingredient stock.
    ingredient.current_stock -= quantity

    ingredient.save(
        update_fields=["current_stock", "updated_at"]
    )

    # Create the wastage record.
    wastage = IngredientWastage.objects.create(
        ingredient=ingredient,
        batch=batch,
        quantity=quantity,
        reason=reason,
        notes=notes,
        recorded_by=recorded_by
    )

    # Record the stock movement.
    IngredientStockMovement.objects.create(
        ingredient=ingredient,
        movement_type=IngredientStockMovement.MovementType.WASTE,
        quantity=quantity,
        recorded_by=recorded_by,
        note=(
            f"Wastage recorded. Batch: {batch.batch_number}. "
            f"Reason: {reason}. {notes}"
        )
    )

    return wastage
