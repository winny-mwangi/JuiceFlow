from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST
from django.db.models import Sum
from django.utils import timezone

from orders.decorators import staff_required
from products.models import ProductSize
from .models import Sale
from .forms import POSSaleForm
from .services import process_sale

# Create your views here.

User = get_user_model()


@staff_required
def dashboard(request):
    today = timezone.localdate()

    sales = Sale.objects.filter(
        created_at__date=today,
        payment_status=Sale.PaymentStatus.PAID
    )

    context = {
        "total_sales": sales.count(),
        "revenue": sales.aggregate(
            total=Sum("total_amount")
        )["total"] or 0,
        "recent_sales": Sale.objects.select_related(
            "cashier"
        )[:10],
    }

    return render(request, "pos/dashboard.html", context)


@staff_required
def new_sale(request):
    products = ProductSize.objects.filter(
        is_available=True,
        product__is_available=True
    ).select_related("product", "product__category")

    if request.method == "POST":
        form = POSSaleForm(request.POST)

        if form.is_valid():
            product_ids = request.POST.getlist("product_size_id")
            quantities = request.POST.getlist("quantity")

            if len(product_ids) != len(quantities):
                messages.error(request, "Invalid sale items.")
                return redirect("pos:new_sale")

            items = [
                {
                    "product_size_id": product_id,
                    "quantity": quantity,
                }
                for product_id, quantity in zip(product_ids, quantities)
            ]

            customer = None
            customer_id = form.cleaned_data.get("customer_id")

            if customer_id:
                customer = get_object_or_404(
                    User,
                    pk=customer_id,
                    role=User.Role.CUSTOMER
                )

            try:
                sale = process_sale(
                    cashier=request.user,
                    items=items,
                    payment_method=form.cleaned_data["payment_method"],
                    amount_received=form.cleaned_data["amount_received"],
                    discount=form.cleaned_data.get("discount") or 0,
                    customer=customer,
                )

                messages.success(
                    request,
                    f"Sale {sale.sale_number} completed successfully."
                )

                return redirect(
                    "pos:receipt",
                    sale_number=sale.sale_number
                )

            except ValidationError as error:
                messages.error(request, " ".join(error.messages))

        else:
            messages.error(request, "Please check the sale details.")

    else:
        form = POSSaleForm()

    return render(request, "pos/sale.html", {
        "products": products,
        "form": form,
    })


@staff_required
def receipt(request, sale_number):
    sale = get_object_or_404(
        Sale.objects.prefetch_related("items"),
        sale_number=sale_number
    )

    return render(request, "pos/receipt.html", {
        "sale": sale
    })


@staff_required
def sales_history(request):
    sales = Sale.objects.select_related(
        "cashier", "customer"
    ).prefetch_related("items")

    return render(request, "pos/sales_history.html", {
        "sales": sales
    })