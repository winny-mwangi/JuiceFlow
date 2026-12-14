from decimal import Decimal

from django.db import transaction
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import IngredientBatch


@transaction.atomic
def consume_ingredient_fefo(ingredient, quantity):

    quantity = Decimal(str(quantity))

    if quantity <= 0:
        raise ValidationError(
            "Consumption quantity must be greater than zero."
        )

    today = timezone.localdate()

    batches = list(
        IngredientBatch.objects
        .select_for_update()
        .filter(
            ingredient=ingredient,
            remaining_quantity__gt=0
        )
        .filter(
            Q(expiry_date__isnull=True) |
            Q(expiry_date__gte=today)
        )
        .order_by(
            F("expiry_date").asc(nulls_last=True),
            "received_at"
        )
    )

    available_stock = sum(
        (batch.remaining_quantity for batch in batches),
        Decimal("0")
    )

    if available_stock < quantity:
        raise ValidationError(
            f"Insufficient unexpired batch stock for {ingredient.name}. "
            f"Available: {available_stock}; Required: {quantity}."
        )

    if ingredient.current_stock < quantity:
        raise ValidationError(
            f"Insufficient recorded stock for {ingredient.name}."
        )

    remaining = quantity
    consumption_records = []

    for batch in batches:

        if remaining <= 0:
            break

        consumed = min(
            batch.remaining_quantity,
            remaining
        )

        batch.remaining_quantity -= consumed

        batch.save(
            update_fields=["remaining_quantity"]
        )

        consumption_records.append({
            "batch": batch.batch_number,
            "quantity_consumed": consumed
        })

        remaining -= consumed

    ingredient.current_stock -= quantity

    ingredient.save(
        update_fields=["current_stock", "updated_at"]
    )

    return consumption_records