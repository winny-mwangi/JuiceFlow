from django.db import transaction
from django.core.exceptions import ValidationError

from .models import (
    ProductionBatch,
    ProductStock,
    ProductStockMovement,
    FinishedProductWastage,
)


@transaction.atomic
def record_finished_product_wastage(
    batch_id,
    quantity,
    reason,
    recorded_by=None,
    notes=""
):
    if quantity <= 0:
        raise ValidationError("Wastage quantity must be greater than zero.")

    batch = (
        ProductionBatch.objects
        .select_for_update()
        .select_related("product_stock")
        .get(id=batch_id)
    )

    stock = (
        ProductStock.objects
        .select_for_update()
        .get(id=batch.product_stock_id)
    )

    if stock.quantity < quantity:
        raise ValidationError(
            "Insufficient finished product stock to record this wastage."
        )

    stock.quantity -= quantity
    stock.save(update_fields=["quantity"])

    wastage = FinishedProductWastage.objects.create(
        production_batch=batch,
        product_stock=stock,
        quantity=quantity,
        reason=reason,
        recorded_by=recorded_by,
        notes=notes,
    )

    ProductStockMovement.objects.create(
        product_stock=stock,
        movement_type=ProductStockMovement.MovementType.WASTE,
        quantity=quantity,
        note=f"Finished goods wastage: {reason}. {notes}",
        recorded_by=recorded_by,
    )

    return wastage