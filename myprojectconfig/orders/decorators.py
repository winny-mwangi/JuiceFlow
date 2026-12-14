from django.shortcuts import redirect
from django.contrib import messages


def staff_required(view_func):

    def wrapper(request, *args, **kwargs):

        allowed_roles = [
            "ADMIN",
            "MANAGER",
            "CASHIER",
            "PRODUCTION",
            "DELIVERY",
        ]

        if not request.user.is_authenticated:
            return redirect("login")

        if (
            request.user.is_superuser
            or request.user.is_staff
            or request.user.role in allowed_roles
        ):
            return view_func(request, *args, **kwargs)

        messages.error(
            request,
            "You are not authorized to access this page."
        )

        return redirect("home")

    return wrapper