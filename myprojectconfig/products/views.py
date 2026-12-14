from django.shortcuts import render, get_object_or_404
from .models import Category, Product

# Create your views here.

def product_list(request):
    products = Product.objects.filter(
        is_available=True
    ).prefetch_related("sizes")

    categories = Category.objects.all()

    category_id = request.GET.get("category")

    if category_id:
        products = products.filter(category_id=category_id)

    context = {
        "products": products,
        "categories": categories,
    }

    return render(request, "products/product_list.html", context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.prefetch_related("sizes"),
        slug=slug,
        is_available=True
    )

    return render(
        request,
        "products/product_detail.html",
        {"product": product}
    )