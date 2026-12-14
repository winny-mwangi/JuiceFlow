from datetime import timedelta

from django.utils import timezone

from .models import IngredientBatch


def get_expiring_batches(days=7):

    today = timezone.localdate()
    expiry_limit = today + timedelta(days=days)

    return IngredientBatch.objects.filter(
        remaining_quantity__gt=0,
        expiry_date__gte=today,
        expiry_date__lte=expiry_limit
    ).select_related("ingredient")


def get_expired_batches():

    today = timezone.localdate()

    return IngredientBatch.objects.filter(
        remaining_quantity__gt=0,
        expiry_date__lt=today
    ).select_related("ingredient")