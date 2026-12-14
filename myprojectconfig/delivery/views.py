from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError

from orders.decorators import staff_required
from orders.models import Order

from .models import DeliveryAssignment

from .forms import DeliveryAssignmentForm

from .services import update_delivery_status

from accounts.decorators import manager_required

# Create your views here.

@staff_required
def dashboard(request):

    if request.user.role == "DELIVERY" and not request.user.is_superuser:
        assignments = DeliveryAssignment.objects.filter(
            assigned_to=request.user
        ).select_related("order", "assigned_to")
    else:
        assignments = DeliveryAssignment.objects.select_related(
            "order", "assigned_to"
        )

    context = {
        "assignments": assignments,
        "total": assignments.count(),
        "assigned": assignments.filter(
            status=DeliveryAssignment.Status.ASSIGNED
        ).count(),
        "in_progress": assignments.filter(
            status=DeliveryAssignment.Status.PICKED_UP
        ).count(),
        "completed": assignments.filter(
            status=DeliveryAssignment.Status.DELIVERED
        ).count(),
    }

    return render(request, "delivery/dashboard.html", context)


@staff_required
def assign_delivery(request):

    if request.user.role not in ["ADMIN", "MANAGER"] and not request.user.is_superuser:
        messages.error(request, "You cannot assign deliveries.")
        return redirect("delivery:dashboard")

    if request.method == "POST":
        form = DeliveryAssignmentForm(request.POST)

        if form.is_valid():
            order = form.cleaned_data["order"]

            if hasattr(order, "delivery_assignment"):
                messages.error(request, "This order already has a delivery assignment.")
            else:
                assignment = form.save(commit=False)
                assignment.assigned_by = request.user
                assignment.save()

                messages.success(request, "Delivery assigned successfully.")
                return redirect("delivery:dashboard")
    else:
        form = DeliveryAssignmentForm()

    return render(request, "delivery/assignments.html", {
        "form": form
    })


@staff_required
@require_POST
def update_status(request, assignment_id):

    assignment = get_object_or_404(
        DeliveryAssignment,
        pk=assignment_id
    )

    new_status = request.POST.get("status")

    try:
        update_delivery_status(
            assignment_id,
            new_status,
            request.user
        )
        messages.success(request, "Delivery status updated successfully.")

    except (ValidationError, ValueError, TypeError) as error:
        messages.error(request, str(error))

    return redirect("delivery:dashboard")