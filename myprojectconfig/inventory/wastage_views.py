from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.exceptions import ValidationError

from orders.decorators import staff_required

from .forms import IngredientWastageForm
from .wastage_services import record_ingredient_wastage
from .models import IngredientWastage


@staff_required
def wastage_dashboard(request):

    if request.method == "POST":

        form = IngredientWastageForm(request.POST)

        if form.is_valid():

            try:
                record_ingredient_wastage(
                    batch_id=form.cleaned_data["batch"].id,
                    quantity=form.cleaned_data["quantity"],
                    reason=form.cleaned_data["reason"],
                    recorded_by=request.user,
                    notes=form.cleaned_data["notes"]
                )

                messages.success(
                    request,
                    "Ingredient wastage recorded successfully."
                )

                return redirect("wastage_dashboard")

            except ValidationError as error:

                form.add_error(None, error)

    else:
        form = IngredientWastageForm()

    wastage_records = (
        IngredientWastage.objects
        .select_related("ingredient", "batch", "recorded_by")
        .all()[:50]
    )

    return render(
        request,
        "inventory/wastage_dashboard.html",
        {
            "form": form,
            "wastage_records": wastage_records
        }
    )