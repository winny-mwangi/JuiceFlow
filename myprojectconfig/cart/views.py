from django.shortcuts import render
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from .models import Cart, CartItem
from products.models import ProductSize

# Create your views here.

@login_required
def cart_detail(request):
    cart, created = Cart.objects.get_or_create(user=request.user)

    return render(request, "cart/cart_detail.html", {
        "cart": cart
    })


@login_required
@require_POST
def add_to_cart(request):
    size_id = request.POST.get("size_id")
    quantity = request.POST.get("quantity", 1)

    try:
        quantity = int(quantity)
        if quantity < 1:
            raise ValueError
    except (ValueError, TypeError):
        messages.error(request, "Please enter a valid quantity.")
        return redirect("product_list")

    size = get_object_or_404(
        ProductSize.objects.select_related("product"),
        id=size_id,
        is_available=True,
        product__is_available=True
    )

    cart, created = Cart.objects.get_or_create(user=request.user)

    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product_size=size,
        defaults={"quantity": quantity}
    )

    if not created:
        item.quantity += quantity
        item.save()

    messages.success(request, "Product added to your cart!")
    return redirect("cart_detail")


@login_required
@require_POST
def update_cart(request, item_id):
    cart = get_object_or_404(Cart, user=request.user)

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart
    )

    try:
        quantity = int(request.POST.get("quantity", 1))

        if quantity < 1:
            raise ValueError

        item.quantity = quantity
        item.save()

        messages.success(request, "Cart updated.")

    except (ValueError, TypeError):
        messages.error(request, "Enter a valid quantity.")

    return redirect("cart_detail")


@login_required
@require_POST
def remove_from_cart(request, item_id):
    cart = get_object_or_404(Cart, user=request.user)

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart
    )

    item.delete()

    messages.success(request, "Product removed from cart.")

    return redirect("cart_detail")