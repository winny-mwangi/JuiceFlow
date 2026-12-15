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
    products = list(
        ProductSize.objects.filter(
            is_available=True,
            product__is_available=True
        ).select_related("product", "product__category")
    )

    if request.method == "POST":
        form = POSSaleForm(request.POST)
        product_ids = request.POST.getlist("product_size_id")
        quantities = request.POST.getlist("quantity")
        items = [
            {
                "product_size_id": product_id,
                "quantity": quantity,
            }
            for product_id, quantity in zip(product_ids, quantities)
        ]

        if form.is_valid():
            if len(product_ids) != len(quantities):
                messages.error(request, "Invalid sale items.")
            else:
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
            messages.error(
                request,
                f"Please check the sale details. {form.errors.as_text()}"
            )

        request.session["pos_new_sale_form"] = {
            field: request.POST.get(field, "")
            for field in (
                "payment_method",
                "amount_received",
                "discount",
                "customer_id",
            )
        }
        request.session["pos_new_sale_items"] = items
        return redirect("pos:new_sale")

    form_data = request.session.pop("pos_new_sale_form", None)
    submitted_items = request.session.pop("pos_new_sale_items", [])
    form = POSSaleForm(initial=form_data)
    sizes_by_id = {str(size.pk): size for size in products}
    restored_items = []
    for item in submitted_items:
        try:
            size = sizes_by_id.get(str(item["product_size_id"]))
            quantity = int(item["quantity"])
        except (KeyError, TypeError, ValueError):
            continue

        if size and quantity > 0:
            restored_items.append({
                "id": str(size.pk),
                "name": size.product.name,
                "size": size.get_size_display(),
                "price": str(size.price),
                "quantity": quantity,
            })

    return render(request, "pos/sale.html", {
        "products": products,
        "form": form,
        "restored_items": restored_items,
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