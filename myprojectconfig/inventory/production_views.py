from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import render, redirect
from django.shortcuts import get_object_or_404
from django.utils import timezone

from orders.decorators import staff_required

from .models import ProductionBatch, Recipe, ProductStock
from .forms import ProductionForm, ProductionPlanningForm
from .services import create_production_batch
from decimal import Decimal
from accounts.decorators import production_required


@staff_required
def production_dashboard(request):
    @production_required
    def recipe_list(request):
     ...

    today = timezone.localdate()

    batches = ProductionBatch.objects.select_related(
        "recipe",
        "product_stock",
        "produced_by",
    ).order_by("-production_date")[:10]

    total_produced = ProductionBatch.objects.aggregate(
        total=Sum("quantity_produced")
    )["total"] or 0

    today_produced = ProductionBatch.objects.filter(
        production_date=today
    ).aggregate(
        total=Sum("quantity_produced")
    )["total"] or 0

    active_recipes = Recipe.objects.filter(
        is_active=True
    ).count()

    available_stock = ProductStock.objects.count()

    context = {
        "batches": batches,
        "total_produced": total_produced,
        "today_produced": today_produced,
        "active_recipes": active_recipes,
        "available_stock": available_stock,
    }

    return render(
        request,
        "inventory/production/dashboard.html",
        context,
    )


@staff_required
def create_production(request):
    @production_required
    def recipe_list(request):
     ...

    form = ProductionForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        try:
            create_production_batch(
                recipe_id=form.cleaned_data["recipe"].id,
                quantity=form.cleaned_data["quantity"],
                expiry_date=form.cleaned_data["expiry_date"],
                user=request.user,
                note=form.cleaned_data["notes"],
            )

            messages.success(
                request,
                "Production batch created successfully. "
                "Ingredient and finished stock have been updated."
            )

            return redirect("production_dashboard")

        except Exception as error:
            messages.error(request, str(error))

    return render(
        request,
        "inventory/production/production_form.html",
        {"form": form},
    )


@staff_required
def production_history(request):
    @production_required
    def recipe_list(request):
     ...

    batches = ProductionBatch.objects.select_related(
        "recipe",
        "product_stock",
        "produced_by",
    ).order_by("-production_date")

    return render(
        request,
        "inventory/production/history.html",
        {"batches": batches},
    )
@staff_required
def production_planner(request):
    @production_required
    def recipe_list(request):
     ...
    form = ProductionPlanningForm(request.GET or None)

    requirements = []
    can_produce = None
    planned_quantity = None

    if request.GET and form.is_valid():
        recipe = form.cleaned_data["recipe"]
        planned_quantity = form.cleaned_data["quantity"]

        multiplier = (
            Decimal(planned_quantity) /
            Decimal(recipe.output_quantity)
        )

        recipe_items = recipe.ingredients.select_related(
            "ingredient"
        ).all()

        for item in recipe_items:
            required = (
                Decimal(item.quantity_required) * multiplier
            )

            available = item.ingredient.current_stock

            requirements.append({
                "ingredient": item.ingredient,
                "required": required,
                "available": available,
                "sufficient": available >= required,
            })

        can_produce = (
            bool(requirements)
            and all(item["sufficient"] for item in requirements)
        )

    return render(
        request,
        "inventory/production/planner.html",
        {
            "form": form,
            "requirements": requirements,
            "can_produce": can_produce,
            "planned_quantity": planned_quantity,
        },
    )
@staff_required
def production_batch_detail(request, batch_id):
    @production_required
    def recipe_list(request):
     ...
    batch = get_object_or_404(
        ProductionBatch.objects.select_related(
            "recipe",
            "product_stock",
            "produced_by",
        ),
        id=batch_id,
    )

    return render(
        request,
        "inventory/production/batch_detail.html",
        {"batch": batch},
    )