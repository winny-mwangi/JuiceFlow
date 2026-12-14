from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Sale, SaleItem
from products.models import ProductSize
from inventory.models import ProductStock, ProductStockMovement


@transaction.atomic
def process_sale(
    cashier,
    items,
    payment_method="CASH",
    amount_received=Decimal("0.00"),
    discount=Decimal("0.00"),
    customer=None,
):
    if not items:
        raise ValidationError("Add at least one product.")

    if payment_method != "CASH":
        raise ValidationError(
            "Only cash payments are currently enabled on POS. "
            "M-Pesa and card integration will be added later."
        )

    amount_received = Decimal(str(amount_received))
    discount = Decimal(str(discount))

    if discount < 0:
        raise ValidationError("Discount cannot be negative.")

    # Aggregate duplicate product sizes.
    quantities = {}

    for item in items:
        try:
            size_id = int(item["product_size_id"])
            quantity = int(item["quantity"])
        except (KeyError, TypeError, ValueError):
            raise ValidationError("Invalid product or quantity.")

        if quantity <= 0:
            raise ValidationError("Quantity must be greater than zero.")

        quantities[size_id] = quantities.get(size_id, 0) + quantity

    # Lock stock records in consistent order.
    stocks = {}

    for size_id in sorted(quantities):
        try:
            stock = (
                ProductStock.objects
                .select_for_update()
                .select_related("product_size__product")
                .get(product_size_id=size_id)
            )
        except ProductStock.DoesNotExist:
            raise ValidationError(
                f"Inventory record missing for product size {size_id}."
            )

        size = stock.product_size

        if not size.is_available or not size.product.is_available:
            raise ValidationError(
                f"{size.product.name} is currently unavailable."
            )

        if stock.quantity < quantities[size_id]:
            raise ValidationError(
                f"Insufficient stock for {size.product.name}. "
                f"Available: {stock.quantity}."
            )

        stocks[size_id] = stock

    subtotal = Decimal("0.00")

    for size_id, quantity in quantities.items():
        subtotal += stocks[size_id].product_size.price * quantity

    if discount > subtotal:
        raise ValidationError("Discount cannot exceed the subtotal.")

    total = subtotal - discount

    if amount_received < total:
        raise ValidationError(
            "Amount received is less than the sale total."
        )

    # Create the sale.
    sale = Sale.objects.create(
        cashier=cashier,
        customer=customer,
        payment_method=payment_method,
        payment_status=Sale.PaymentStatus.PAID,
        subtotal=subtotal,
        discount=discount,
        total_amount=total,
        amount_received=amount_received,
        change_given=amount_received - total,
    )

    # Create sale items and deduct inventory.
    for size_id, quantity in quantities.items():
        stock = stocks[size_id]
        size = stock.product_size

        SaleItem.objects.create(
            sale=sale,
            product_size=size,
            product_name=size.product.name,
            size_name=size.get_size_display(),
            unit_price=size.price,
            quantity=quantity,
            line_total=size.price * quantity,
        )

        stock.quantity -= quantity
        stock.save(update_fields=["quantity", "updated_at"])

        ProductStockMovement.objects.create(
            product_stock=stock,
            sale=sale,
            movement_type=ProductStockMovement.MovementType.SALE,
            quantity=quantity,
            recorded_by=cashier,
            note=f"POS sale {sale.sale_number}",
        )

    return sale