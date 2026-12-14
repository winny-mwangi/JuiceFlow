from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from .models import Supplier, IngredientPurchase
from .forms import (
    SupplierForm,
    IngredientPurchaseForm,
    IngredientPurchaseItemFormSet,
)
from .procurement_services import receive_purchase
from orders.decorators import staff_required


@staff_required
def supplier_list(request):
    suppliers = Supplier.objects.all().order_by("name")

    return render(
        request,
        "inventory/procurement/supplier_list.html",
        {"suppliers": suppliers},
    )


@staff_required
def supplier_create(request):
    form = SupplierForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Supplier registered successfully.")
        return redirect("supplier_list")

    return render(
        request,
        "inventory/procurement/supplier_form.html",
        {"form": form},
    )


@staff_required
def purchase_list(request):
    purchases = IngredientPurchase.objects.select_related(
        "supplier"
    ).order_by("-created_at")

    return render(
        request,
        "inventory/procurement/purchase_list.html",
        {"purchases": purchases},
    )


@staff_required
def purchase_create(request):
    form = IngredientPurchaseForm(request.POST or None)

    formset = IngredientPurchaseItemFormSet(
        request.POST or None
    )

    if request.method == "POST":
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                purchase = form.save(commit=False)
                purchase.created_by = request.user
                purchase.save()

                formset.instance = purchase
                items = formset.save()

                purchase.total_amount = sum(
                    (item.line_total for item in items),
                    Decimal("0.00"),
                )
                purchase.save(update_fields=["total_amount"])

            messages.success(
                request,
                "Ingredient purchase created successfully."
            )

            return redirect(
                "purchase_detail",
                purchase_id=purchase.id,
            )

    return render(
        request,
        "inventory/procurement/purchase_form.html",
        {
            "form": form,
            "formset": formset,
        },
    )


@staff_required
def purchase_detail(request, purchase_id):
    purchase = get_object_or_404(
        IngredientPurchase.objects.select_related("supplier"),
        id=purchase_id,
    )

    return render(
        request,
        "inventory/procurement/purchase_detail.html",
        {"purchase": purchase},
    )


@staff_required
def receive_ingredient_purchase(request, purchase_id):
    if request.method != "POST":
        return redirect(
            "purchase_detail",
            purchase_id=purchase_id,
        )

    purchase = get_object_or_404(
        IngredientPurchase,
        id=purchase_id,
    )

    try:
        receive_purchase(
            purchase=purchase,
            received_by=request.user,
        )

        messages.success(
            request,
            "Purchase received and inventory updated successfully."
        )

    except Exception as error:
        messages.error(request, str(error))

    return redirect(
        "purchase_detail",
        purchase_id=purchase_id,
    )
