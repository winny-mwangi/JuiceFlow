from django.urls import path
from . import views

app_name = "pos"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("new-sale/", views.new_sale, name="new_sale"),
    path("receipt/<str:sale_number>/", views.receipt, name="receipt"),
    path("sales-history/", views.sales_history, name="sales_history"),
]