from decimal import Decimal

from django.db import transaction
from django.core.exceptions import ValidationError

from .models import (
    IngredientPurchase,
    IngredientPurchaseItem,
    IngredientBatch,
    IngredientStockMovement
)


@transaction.atomic
def receive_purchase(purchase_id, received_by, batch_details=None):

    purchase = IngredientPurchase.objects.select_for_update().get(
        pk=purchase_id
    )

    if purchase.status != IngredientPurchase.Status.DRAFT:
        raise ValidationError(
            "Only draft purchases can be received."
        )

    items = purchase.items.select_related("ingredient")

    if not items.exists():
        raise ValidationError(
            "This purchase has no ingredients."
        )

    total = Decimal("0.00")

    for item in items:

        ingredient = item.ingredient.__class__.objects.select_for_update().get(
            pk=item.ingredient_id
        )

        details = (batch_details or {}).get(item.pk, {})

        batch_number = details.get(
            "batch_number",
            f"{purchase.reference_number}-{item.pk}"
        )

        expiry_date = details.get("expiry_date")

        if IngredientBatch.objects.filter(
            ingredient=ingredient,
            batch_number=batch_number
        ).exists():
            raise ValidationError(
                f"Batch number {batch_number} already exists."
            )

        IngredientBatch.objects.create(
            ingredient=ingredient,
            purchase_item=item,
            batch_number=batch_number,
            quantity_received=item.quantity,
            remaining_quantity=item.quantity,
            expiry_date=expiry_date
        )

        ingredient.current_stock += item.quantity
        ingredient.save(update_fields=["current_stock"])

        IngredientStockMovement.objects.create(
            ingredient=ingredient,
            movement_type="IN",
            quantity=item.quantity,
            notes=f"Purchase received: {purchase.reference_number}",
            recorded_by=received_by
        )

        total += item.line_total

    purchase.total_amount = total
    purchase.status = IngredientPurchase.Status.RECEIVED
    purchase.save(update_fields=["total_amount", "status"])

    return purchase