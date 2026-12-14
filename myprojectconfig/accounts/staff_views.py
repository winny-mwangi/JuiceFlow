from django.shortcuts import render, get_object_or_404
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden

from orders.decorators import staff_required

from accounts.decorators import admin_required

User = get_user_model()


def can_manage_customers(user):
    return (
        user.is_superuser
        or user.role in ["ADMIN", "MANAGER", "CASHIER"]
    )


@staff_required
def customer_list(request):

    if not can_manage_customers(request.user):
        return HttpResponseForbidden("You cannot access customer management.")

    customers = User.objects.filter(
        role=User.Role.CUSTOMER
    ).annotate(
        total_orders=Count("orders", distinct=True),
        total_spent=Sum("orders__total_amount"),
    ).order_by("-date_joined")

    search = request.GET.get("search", "").strip()

    if search:
        customers = customers.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
        )

    paginator = Paginator(customers, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    statistics = User.objects.filter(
        role=User.Role.CUSTOMER
    ).aggregate(
        total_customers=Count("id")
    )

    context = {
        "page_obj": page_obj,
        "search": search,
        "total_customers": statistics["total_customers"],
    }

    return render(
        request,
        "accounts/customer_list.html",
        context
    )


@staff_required
def customer_detail(request, customer_id):

    if not can_manage_customers(request.user):
        return HttpResponseForbidden("You cannot access customer records.")

    customer = get_object_or_404(
        User,
        pk=customer_id,
        role=User.Role.CUSTOMER
    )

    orders = customer.orders.all()

    statistics = orders.aggregate(
        total_spent=Sum("total_amount"),
        total_orders=Count("id"),
    )

    context = {
        "customer": customer,
        "orders": orders,
        "total_spent": statistics["total_spent"] or 0,
        "total_orders": statistics["total_orders"],
    }

    return render(
        request,
        "accounts/customer_detail.html",
        context
    )