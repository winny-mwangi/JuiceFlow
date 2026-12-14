from django.urls import path
from . import views

app_name = "delivery"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("assign/", views.assign_delivery, name="assign_delivery"),
    path(
        "update/<int:assignment_id>/",
        views.update_status,
        name="update_status"
    ),
]