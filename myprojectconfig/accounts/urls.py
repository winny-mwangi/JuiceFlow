from django.urls import path
from django.contrib.auth import views as auth_views

from . import views
from . import staff_views


urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(
        template_name="accounts/login.html"
    ), name="login"),
    path("logout/", views.user_logout, name="logout"),
    path("profile/", views.profile, name="profile"),
    path(
    "staff/customers/",
    staff_views.customer_list,
    name="customer_list"
),

path(
    "staff/customers/<int:customer_id>/",
    staff_views.customer_detail,
    name="customer_detail"
),
]