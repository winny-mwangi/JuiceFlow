from django.shortcuts import render, redirect
from django.contrib import messages

from orders.decorators import staff_required
from .forms import FinishedProductWastageForm
from .models import FinishedProductWastage
from .finished_wastage_services import (
    record_finished_product_wastage,
)


@staff_required
def finished_wastage_dashboard(request):

    if request.method == "POST":
        form = FinishedProductWastageForm(request.POST)

        if form.is_valid():
            try:
                record_finished_product_wastage(
                    batch_id=form.cleaned_data["production_batch"].id,
                    quantity=form.cleaned_data["quantity"],
                    reason=form.cleaned_data["reason"],
                    recorded_by=request.user,
                    notes=form.cleaned_data["notes"],
                )

                messages.success(
                    request,
                    "Finished product wastage recorded successfully."
                )

                return redirect("finished_wastage_dashboard")

            except Exception as error:
                messages.error(request, str(error))

    else:
        form = FinishedProductWastageForm()

    records = (
        FinishedProductWastage.objects
        .select_related(
            "production_batch",
            "product_stock",
            "recorded_by",
        )
        .order_by("-created_at")
    )

    return render(
        request,
        "inventory/finished_wastage_dashboard.html",
        {
            "form": form,
            "records": records,
        }
    )