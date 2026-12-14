from django.shortcuts import render

from orders.decorators import staff_required
from .finished_expiry_services import (
    get_expiring_finished_batches,
    get_expired_finished_batches,
)


@staff_required
def finished_expiry_dashboard(request):
    expiring_batches = get_expiring_finished_batches(days=7)
    expired_batches = get_expired_finished_batches()

    context = {
        "expiring_batches": expiring_batches,
        "expired_batches": expired_batches,
        "expiring_count": expiring_batches.count(),
        "expired_count": expired_batches.count(),
    }

    return render(
        request,
        "inventory/finished_expiry_dashboard.html",
        context,
    )