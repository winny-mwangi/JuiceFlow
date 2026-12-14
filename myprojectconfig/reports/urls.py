from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path(
        "",
        views.analytics_dashboard,
        name="dashboard"
    ),
]