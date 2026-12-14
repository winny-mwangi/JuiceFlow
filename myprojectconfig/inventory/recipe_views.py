from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from orders.decorators import staff_required
from .models import Recipe
from .forms import RecipeForm, RecipeIngredientFormSet


@staff_required
def recipe_list(request):
    recipes = Recipe.objects.select_related(
        "product_size",
        "product_size__product",
    ).prefetch_related(
        "ingredients__ingredient"
    ).order_by("-id")

    return render(
        request,
        "inventory/recipes/recipe_list.html",
        {"recipes": recipes},
    )


@staff_required
def recipe_create(request):
    form = RecipeForm(request.POST or None)
    formset = RecipeIngredientFormSet(request.POST or None)

    if request.method == "POST":
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                recipe = form.save()
                formset.instance = recipe
                formset.save()

            messages.success(request, "Recipe created successfully.")
            return redirect("recipe_list")

    return render(
        request,
        "inventory/recipes/recipe_form.html",
        {"form": form, "formset": formset, "title": "Create Recipe"},
    )


@staff_required
def recipe_edit(request, recipe_id):
    recipe = get_object_or_404(Recipe, id=recipe_id)

    form = RecipeForm(request.POST or None, instance=recipe)
    formset = RecipeIngredientFormSet(
        request.POST or None,
        instance=recipe,
    )

    if request.method == "POST":
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()

            messages.success(request, "Recipe updated successfully.")
            return redirect("recipe_list")

    return render(
        request,
        "inventory/recipes/recipe_form.html",
        {"form": form, "formset": formset, "title": "Edit Recipe"},
    )