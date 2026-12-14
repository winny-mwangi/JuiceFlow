from django.urls import path
from . import views

urlpatterns = [
    path(
        "success/<str:order_number>/",
        views.order_success,
        name="order_success"
    ),

    path(
        "my-orders/",
        views.order_history,
        name="order_history"
    ),

    path(
        "my-orders/<str:order_number>/",
        views.order_detail,
        name="order_detail"
    ),

path(
    "staff/dashboard/",
    views.staff_dashboard,
    name="staff_dashboard"
),

path(
    "staff/update/<str:order_number>/",
    views.update_order_status,
    name="update_order_status"
),
]