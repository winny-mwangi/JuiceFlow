from django.shortcuts import render
from django.db.models import Prefetch
from products.models import Category, Product, ProductSize

# Create your views here.
def home(request):
    available_sizes = ProductSize.objects.filter(
        is_available=True
    ).order_by("price")

    products = list(
        Product.objects.filter(
            is_available=True,
            is_featured=True,
        ).select_related(
            "category"
        ).prefetch_related(
            Prefetch("sizes", queryset=available_sizes)
        ).order_by("name")[:4]
    )

    if not products:
        products = list(
            Product.objects.filter(
                is_available=True
            ).select_related(
                "category"
            ).prefetch_related(
                Prefetch("sizes", queryset=available_sizes)
            ).order_by("-created_at")[:4]
        )

    categories = Category.objects.filter(
        products__in=products
    ).distinct().order_by("name")

    return render(
        request,
        "core/home.html",
        {
            "products": products,
            "hero_product": next(
                (product for product in products if product.image),
                products[0] if products else None,
            ),
            "categories": categories,
        },
    )