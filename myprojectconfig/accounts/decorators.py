from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):

    def decorator(view_func):

        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):

            user = request.user

            if not user.is_active:
                raise PermissionDenied

            if user.is_superuser:
                return view_func(request, *args, **kwargs)

            if user.role not in allowed_roles:
                raise PermissionDenied

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def admin_required(view_func):
    return role_required("ADMIN")(view_func)


def manager_required(view_func):
    return role_required("ADMIN", "MANAGER")(view_func)


def cashier_required(view_func):
    return role_required("ADMIN", "MANAGER", "CASHIER")(view_func)


def production_required(view_func):
    return role_required("ADMIN", "MANAGER", "PRODUCTION")(view_func)


def delivery_required(view_func):
    return role_required("ADMIN", "MANAGER", "DELIVERY")(view_func)


def staff_required(view_func):
    return role_required(
        "ADMIN", "MANAGER", "CASHIER", "PRODUCTION", "DELIVERY"
    )(view_func)


def user_has_role(user, *roles):

    if not user.is_authenticated or not user.is_active:
        return False

    return user.is_superuser or user.role in roles