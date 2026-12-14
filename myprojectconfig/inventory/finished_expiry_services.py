from datetime import timedelta

from django.utils import timezone

from .models import ProductionBatch


def get_expiring_finished_batches(days=7):
    """
    Return finished juice batches expiring within the specified number of days.
    """
    today = timezone.localdate()
    end_date = today + timedelta(days=days)

    return (
        ProductionBatch.objects
        .select_related(
            "recipe",
            "product_stock",
            "product_stock__product_size",
            "product_stock__product_size__product",
            "produced_by",
        )
        .filter(
            expiry_date__gte=today,
            expiry_date__lte=end_date,
        )
        .order_by("expiry_date")
    )


def get_expired_finished_batches():
    """
    Return finished juice batches whose expiry dates have passed.
    """
    today = timezone.localdate()

    return (
        ProductionBatch.objects
        .select_related(
            "recipe",
            "product_stock",
            "product_stock__product_size",
            "product_stock__product_size__product",
        )
        .filter(expiry_date__lt=today)
        .order_by("expiry_date")
    )