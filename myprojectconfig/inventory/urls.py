from django.urls import path
from . import views
from . import recipe_views
from . import production_views
from .import wastage_views
from .import procurement_views
from .expiry_views import finished_expiry_dashboard
from .finished_wastage_views import finished_wastage_dashboard

urlpatterns = [
    path(
        "ingredients/",
        views.ingredient_stock,
        name="ingredient_stock"
    ),
    path(
        "finished-stock/",
        views.finished_stock,
        name="finished_stock"
    ),
    path(
    "expiry/",
    views.expiry_dashboard,
    name="expiry_dashboard"
),
path(
    "wastage/",
    wastage_views.wastage_dashboard,
    name="wastage_dashboard"
),
 path(
        "procurement/suppliers/",
        procurement_views.supplier_list,
        name="supplier_list",
    ),
    path(
        "procurement/suppliers/add/",
        procurement_views.supplier_create,
        name="supplier_create",
    ),
    path(
        "procurement/purchases/",
        procurement_views.purchase_list,
        name="purchase_list",
    ),
    path(
        "procurement/purchases/add/",
        procurement_views.purchase_create,
        name="purchase_create",
    ),
    path(
        "procurement/purchases/<int:purchase_id>/",
        procurement_views.purchase_detail,
        name="purchase_detail",
    ),
    path(
        "procurement/purchases/<int:purchase_id>/receive/",
        procurement_views.receive_ingredient_purchase,
        name="receive_ingredient_purchase",
    ),
    path("recipes/", recipe_views.recipe_list, name="recipe_list"),

path("recipes/add/", recipe_views.recipe_create, name="recipe_create"),

path(
    "recipes/<int:recipe_id>/edit/",
    recipe_views.recipe_edit,
    name="recipe_edit",
),
path(
    "production/",
    production_views.production_dashboard,
    name="production_dashboard",
),

path(
    "production/create/",
    production_views.create_production,
    name="create_production",
),

path(
    "production/history/",
    production_views.production_history,
    name="production_history",
),
path(
    "production/planner/",
    production_views.production_planner,
    name="production_planner",
),
path(
    "production/batches/<int:batch_id>/",
    production_views.production_batch_detail,
    name="production_batch_detail",
),
path(
    "expiry/finished/",
    finished_expiry_dashboard,
    name="finished_expiry_dashboard",
),
path(
    "wastage/finished/",
    finished_wastage_dashboard,
    name="finished_wastage_dashboard",
),
]