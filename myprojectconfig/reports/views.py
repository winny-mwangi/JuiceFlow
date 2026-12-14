from datetime import timedelta
from decimal import Decimal

from django.shortcuts import render
from django.db.models import Sum, Count, F
from django.utils import timezone

from orders.models import Order, OrderItem
from pos.models import Sale, SaleItem
from inventory.models import (Ingredient, IngredientWastage, ProductStock, ProductionBatch)
from orders.decorators import staff_required

# Create your views here.

@staff_required
def analytics_dashboard(request):

    today = timezone.localdate()

    week_start = today - timedelta(days=6)

    month_start = today.replace(day=1)

    # --------------------------------
    # ONLINE ORDER REVENUE
    # --------------------------------

    paid_orders = Order.objects.filter(
        payment_status="PAID"
    )

    daily_online_revenue = paid_orders.filter(
        created_at__date=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    weekly_online_revenue = paid_orders.filter(
        created_at__date__gte=week_start,
        created_at__date__lte=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    monthly_online_revenue = paid_orders.filter(
        created_at__date__gte=month_start,
        created_at__date__lte=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    # --------------------------------
    # POS REVENUE
    # --------------------------------

    paid_sales = Sale.objects.filter(
        payment_status="PAID"
    )

    daily_pos_revenue = paid_sales.filter(
        created_at__date=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    weekly_pos_revenue = paid_sales.filter(
        created_at__date__gte=week_start,
        created_at__date__lte=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    monthly_pos_revenue = paid_sales.filter(
        created_at__date__gte=month_start,
        created_at__date__lte=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    # --------------------------------
    # COMBINED REVENUE
    # --------------------------------

    daily_revenue = daily_online_revenue + daily_pos_revenue

    weekly_revenue = weekly_online_revenue + weekly_pos_revenue

    monthly_revenue = monthly_online_revenue + monthly_pos_revenue

    daily_transactions = (
        paid_orders.filter(created_at__date=today).count()
        + paid_sales.filter(created_at__date=today).count()
    )

    # --------------------------------
    # ORDER ANALYTICS
    # --------------------------------

    total_orders = Order.objects.count()

    pending_orders = Order.objects.filter(
        status="PENDING"
    ).count()

    processing_orders = Order.objects.filter(
        status="PROCESSING"
    ).count()

    completed_orders = Order.objects.filter(
        status="COMPLETED"
    ).count()

    cancelled_orders = Order.objects.filter(
        status="CANCELLED"
    ).count()

    # --------------------------------
    # PRODUCT ANALYTICS
    # --------------------------------

    online_products = OrderItem.objects.filter(
        order__payment_status="PAID"
    ).values(
        "product_name",
        "product_size"
    ).annotate(
        units_sold=Sum("quantity"),
        revenue=Sum("line_total")
    )

    pos_products = SaleItem.objects.filter(
        sale__payment_status="PAID"
    ).values(
        "product_name",
        "size_name"
    ).annotate(
        units_sold=Sum("quantity"),
        revenue=Sum("line_total")
    )

    product_sales = {}

    for item in online_products:

        key = (
            item["product_name"],
            item["product_size"]
        )

        product_sales[key] = {
            "name": item["product_name"],
            "size": item["product_size"],
            "quantity": item["units_sold"],
            "revenue": item["revenue"] or Decimal("0.00")
        }

    for item in pos_products:

        key = (
            item["product_name"],
            item["size_name"]
        )

        if key not in product_sales:
            product_sales[key] = {
                "name": item["product_name"],
                "size": item["size_name"],
                "quantity": 0,
                "revenue": Decimal("0.00")
            }

        product_sales[key]["quantity"] += item["units_sold"]
        product_sales[key]["revenue"] += (
            item["revenue"] or Decimal("0.00")
        )

    best_selling_products = sorted(
        product_sales.values(),
        key=lambda item: item["quantity"],
        reverse=True
    )[:10]

    # INVENTORY ANALYTICS

    ingredients = Ingredient.objects.all()

    low_stock_ingredients = [
        ingredient
        for ingredient in ingredients
        if ingredient.is_low_stock
    ]

    finished_stock = ProductStock.objects.select_related(
        "product_size",
        "product_size__product"
    )

    low_stock_products = [
        stock
        for stock in finished_stock
        if stock.is_low_stock
    ]

    # --------------------------------
    # PRODUCTION ANALYTICS
    # --------------------------------

    production_today = ProductionBatch.objects.filter(
        production_date=today
    ).aggregate(
        total=Sum("quantity_produced")
    )["total"] or 0

    total_production = ProductionBatch.objects.aggregate(
        total=Sum("quantity_produced")
    )["total"] or 0

    # --------------------------------
    # WASTAGE ANALYTICS
    # --------------------------------

    wastage_today = IngredientWastage.objects.filter(
        created_at__date=today
    ).aggregate(
        total=Sum("quantity")
    )["total"] or Decimal("0.00")

    total_wastage = IngredientWastage.objects.aggregate(
        total=Sum("quantity")
    )["total"] or Decimal("0.00")

    context = {
        "today": today,

        "daily_revenue": daily_revenue,
        "weekly_revenue": weekly_revenue,
        "monthly_revenue": monthly_revenue,

        "daily_transactions": daily_transactions,

        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "processing_orders": processing_orders,
        "completed_orders": completed_orders,
        "cancelled_orders": cancelled_orders,

        "best_selling_products": best_selling_products,

        "low_stock_ingredients": low_stock_ingredients,
        "low_stock_products": low_stock_products,

        "production_today": production_today,
        "total_production": total_production,

        "wastage_today": wastage_today,
        "total_wastage": total_wastage,
    }

    return render(
        request,
        "reports/analytics_dashboard.html",
        context
    )