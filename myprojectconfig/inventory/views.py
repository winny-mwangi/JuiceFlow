from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F
from django.contrib.auth.decorators import login_required
  
from orders.decorators import staff_required

from .forms import IngredientMovementForm, IngredientMovementForm, ProductionForm, FinishedStockMovementForm
from .models import IngredientStockMovement, ProductionBatch, Ingredient, ProductStock, ProductStockMovement
from .services import consume_ingredient, consume_ingredient, create_production_batch, receive_ingredient, receive_ingredient, adjust_finished_stock
from .expiry_services import (get_expired_batches, get_expiring_batches)


@staff_required
def production_dashboard(request):

    if request.method == "POST":
        form = ProductionForm(request.POST)

        if form.is_valid():
            try:
                batch = create_production_batch(
                    recipe_id=form.cleaned_data["recipe"].id,
                    product_stock_id=form.cleaned_data["product_stock"].id,
                    quantity=form.cleaned_data["quantity"],
                    expiry_date=form.cleaned_data["expiry_date"],
                    user=request.user,
                    note=form.cleaned_data["note"]
                )

                messages.success(
                    request,
                    f"Production completed successfully! "
                    f"Batch number: {batch.batch_number}"
                )

                return redirect("production_dashboard")

            except ValidationError as error:
                form.add_error(None, error)

    else:
        form = ProductionForm()

    batches = ProductionBatch.objects.select_related(
        "recipe",
        "product_stock__product_size__product",
        "produced_by"
    ).order_by("-created_at")[:10]

    context = {
        "form": form,
        "batches": batches,
        "total_batches": ProductionBatch.objects.count(),
        "total_ingredients": Ingredient.objects.filter(
            is_active=True
        ).count(),
        "low_stock_ingredients": Ingredient.objects.filter(
            is_active=True,
            current_stock__lte=models.F("reorder_level")
        ).count(),
        "finished_products": ProductStock.objects.count(),
    }

    return render(
        request,
        "inventory/production_dashboard.html",
        context
    )

@staff_required
def ingredient_stock(request):

    if request.method == "POST":
        form =  IngredientMovementForm(request.POST)

        if form.is_valid():
            ingredient = form.cleaned_data["ingredient"]
            movement_type = form.cleaned_data["movement_type"]
            quantity = form.cleaned_data["quantity"]
            note = form.cleaned_data["note"]

            try:
                if movement_type == "PURCHASE":
                    receive_ingredient(
                        ingredient_id=ingredient.id,
                        quantity=quantity,
                        user=request.user,
                        note=note
                    )

                    messages.success(
                        request,
                        f"{ingredient.name} stock received successfully."
                    )

                else:
                     consume_ingredient(
                        ingredient_id=ingredient.id,
                        quantity=quantity,
                        user=request.user,
                        note=note,
                        movement_type="WASTE"
                    )

                messages.success(
                        request,
                        f"{ingredient.name} wastage recorded successfully."
                    )

                return redirect("ingredient_stock")

            except ValidationError as error:
                form.add_error(None, error)

    else:
        form = IngredientMovementForm()

    ingredients = Ingredient.objects.filter(
        is_active=True
    ).order_by("name")

    movements = IngredientStockMovement.objects.select_related(
        "ingredient",
        "recorded_by"
    ).order_by("-created_at")[:20]

    context = {
        "form": form,
        "ingredients": ingredients,
        "movements": movements,
        "low_stock_count": ingredients.filter(
            current_stock__lte=models.F("reorder_level")
        ).count(),
    }

    return render(
        request,
        "inventory/ingredient_stock.html",
        context
    )
@staff_required
def finished_stock(request):

    if request.method == "POST":
        form = FinishedStockMovementForm(request.POST)

        if form.is_valid():
            try:
                product_stock = form.cleaned_data["product_stock"]

                adjust_finished_stock(
                    product_stock_id=product_stock.id,
                    quantity=form.cleaned_data["quantity"],
                    direction=form.cleaned_data["movement_type"],
                    user=request.user,
                    note=form.cleaned_data["note"]
                )

                messages.success(
                    request,
                    "Finished product stock updated successfully."
                )

                return redirect("finished_stock")

            except ValidationError as error:
                form.add_error(None, error)

    else:
        form = FinishedStockMovementForm()

    products = ProductStock.objects.select_related(
        "product_size__product"
    ).order_by("product_size__product__name")

    movements = ProductStockMovement.objects.select_related(
        "product_stock__product_size__product",
        "recorded_by"
    ).order_by("-created_at")[:20]

    context = {
        "form": form,
        "products": products,
        "movements": movements,
        "low_stock_count": products.filter(
            quantity__lte=F("reorder_level")
        ).count(),
        "total_units": sum(item.quantity for item in products),
    }

    return render(
        request,
        "inventory/finished_stock.html",
        context
    )@staff_required
def expiry_dashboard(request):

    expiring_batches = get_expiring_batches(days=7)
    expired_batches = get_expired_batches()

    return render(
        request,
        "inventory/expiry_dashboard.html",
        {
            "expiring_batches": expiring_batches,
            "expired_batches": expired_batches,
        }
    )
