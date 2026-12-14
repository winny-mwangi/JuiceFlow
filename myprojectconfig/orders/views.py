from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Sum
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError

from cart.models import Cart

from .models import Order, OrderItem, OrderStatusHistory

from .forms import CheckoutForm

from .decorators import staff_required

from inventory.services import (deduct_order_stock, restore_order_stock)


@login_required
def checkout(request):

    cart, created = Cart.objects.get_or_create(user=request.user)

    cart_items = list(
        cart.items.select_related(
            "product_size__product"
        )
    )

    if not cart_items:
        messages.warning(request, "Your cart is empty.")
        return redirect("product_list")

    delivery_fee = Decimal("0.00")

    if request.method == "POST":

        form = CheckoutForm(request.POST)

        if form.is_valid():

            # Check product availability
            unavailable_items = [
                item for item in cart_items
                if not item.product_size.is_available
                or not item.product_size.product.is_available
            ]

            if unavailable_items:
                messages.error(
                    request,
                    "Some products in your cart are no longer available."
                )
                return redirect("cart_detail")

            # Calculate subtotal
            subtotal = sum(
                (
                    item.product_size.price * item.quantity
                    for item in cart_items
                ),
                Decimal("0.00")
            )

            fulfilment = form.cleaned_data["fulfilment_method"]
            delivery_area = form.cleaned_data["delivery_location"]

            delivery_fee = (
                delivery_area.delivery_fee
                if (
                    fulfilment == Order.Fulfilment.DELIVERY
                    and delivery_area
                )
                else Decimal("0.00")
            )

            total_amount = subtotal + delivery_fee

            with transaction.atomic():

                # Create the main order
                order = Order.objects.create(
                    customer=request.user,
                    customer_name=form.cleaned_data["customer_name"],
                    phone_number=form.cleaned_data["phone_number"],
                    fulfilment_method=fulfilment,
                    payment_method=form.cleaned_data["payment_method"],
                    delivery_address=form.cleaned_data["delivery_address"] or "",
                    delivery_location=(
                        delivery_area.name
                        if (
                            fulfilment == Order.Fulfilment.DELIVERY
                            and delivery_area
                        )
                        else ""
                    ),
                    customer_notes=form.cleaned_data["customer_notes"] or "",
                    subtotal=subtotal,
                    delivery_fee=delivery_fee,
                    total_amount=total_amount,
                )

                # Save individual order items
                for item in cart_items:

                    OrderItem.objects.create(
                        order=order,
                        product_name=item.product_size.product.name,
                        product_size=item.product_size,
                        unit_price=item.product_size.price,
                        quantity=item.quantity,
                    )

                # Record initial order status
                OrderStatusHistory.objects.create(
                    order=order,
                    previous_status="",
                    new_status=Order.Status.PENDING,
                    note="Order successfully placed.",
                    changed_by=request.user,
                )

                # Empty the cart
                cart.items.all().delete()

            messages.success(
                request,
                "Your order has been placed successfully!"
            )

            return redirect(
                "order_success",
                order_number=order.order_number
            )

        delivery_area = form.cleaned_data.get("delivery_location")
        if (
            form.cleaned_data.get("fulfilment_method")
            == Order.Fulfilment.DELIVERY
            and delivery_area
        ):
            delivery_fee = delivery_area.delivery_fee

    else:
        form = CheckoutForm(initial={
            "customer_name": request.user.get_full_name(),
            "phone_number": request.user.phone or "",
        })

    subtotal = sum(
        (
            item.product_size.price * item.quantity
            for item in cart_items
        ),
        Decimal("0.00")
    )

    return render(request, "orders/checkout.html", {
        "form": form,
        "cart": cart,
        "cart_items": cart_items,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
    })


@login_required
def order_success(request, order_number):

    order = get_object_or_404(
        Order,
        order_number=order_number,
        customer=request.user
    )

    return render(request, "orders/order_success.html", {
        "order": order
    })

@login_required
def order_history(request):

    orders = Order.objects.filter(
        customer=request.user
    ).order_by("-created_at")

    return render(request, "orders/order_history.html", {
        "orders": orders
    })


@login_required
def order_detail(request, order_number):

    order = get_object_or_404(
        Order.objects.prefetch_related(
            "items",
            "status_history"
        ),
        order_number=order_number,
        customer=request.user
    )

    return render(request, "orders/order_detail.html", {
        "order": order
    })
@staff_required
def staff_dashboard(request):

    orders = Order.objects.select_related(
        "customer"
    ).order_by("-created_at")

    context = {
        "orders": orders[:10],

        "total_orders": Order.objects.count(),

        "pending_orders": Order.objects.filter(
            status=Order.Status.PENDING
        ).count(),

        "processing_orders": Order.objects.filter(
            status=Order.Status.PROCESSING
        ).count(),

        "completed_orders": Order.objects.filter(
            status=Order.Status.COMPLETED
        ).count(),

        "total_sales": Order.objects.filter(
            payment_status=Order.PaymentStatus.PAID
        ).aggregate(
            total=Sum("total_amount")
        )["total"] or Decimal("0.00"),
    }

    return render(
        request,
        "orders/staff_dashboard.html",
        context
    )


@staff_required
@require_POST
def update_order_status(request, order_number):

    new_status = request.POST.get("status")
    note = request.POST.get("note", "").strip()

    valid_statuses = [
        choice[0] for choice in Order.Status.choices
    ]

    if new_status not in valid_statuses:
        messages.error(request, "Invalid order status.")
        return redirect("staff_dashboard")

    try:
        with transaction.atomic():

            order = get_object_or_404(
                Order.objects.select_for_update(),
                order_number=order_number
            )

            previous_status = order.status

            if previous_status == Order.Status.CANCELLED:
                raise ValidationError(
                    "A cancelled order cannot be reopened."
                )

            if previous_status != new_status:

                # Deduct stock when the order enters a fulfilment status.
                stock_required_statuses = [
                    Order.Status.CONFIRMED,
                    Order.Status.PROCESSING,
                    Order.Status.READY,
                    Order.Status.OUT_FOR_DELIVERY,
                    Order.Status.COMPLETED,
                ]

                if new_status in stock_required_statuses:
                    deduct_order_stock(order, request.user)

                # Restore stock when a deducted order is cancelled.
                elif new_status == Order.Status.CANCELLED:
                    restore_order_stock(order, request.user)

                order.status = new_status

                order.save(
                    update_fields=["status", "updated_at"]
                )

                OrderStatusHistory.objects.create(
                    order=order,
                    previous_status=previous_status,
                    new_status=new_status,
                    note=note or f"Order status changed to {new_status}.",
                    changed_by=request.user,
                )

        messages.success(
            request,
            f"Order {order_number} updated successfully."
        )

    except ValidationError as error:
        messages.error(
            request,
            " ".join(error.messages)
        )

    return redirect("staff_dashboard")