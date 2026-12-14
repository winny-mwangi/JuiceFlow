from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from cart.models import Cart, CartItem
from delivery.models import DeliveryArea
from products.models import Category, Product, ProductSize

from .models import Order


class CheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="shopper@example.com",
            password="test-password-123",
            first_name="Sam",
            last_name="Shopper",
            phone="0712345678",
        )
        self.client.force_login(self.user)
        category = Category.objects.create(name="Juice")
        product = Product.objects.create(
            name="Orange Juice",
            slug="orange-juice",
            category=category,
            description="Fresh orange juice",
        )
        size = ProductSize.objects.create(
            product=product,
            size=ProductSize.SizeChoices.SMALL,
            price=Decimal("150.00"),
        )
        self.cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(
            cart=self.cart,
            product_size=size,
            quantity=2,
        )

    def test_pickup_checkout_saves_order_and_clears_cart(self):
        response = self.client.post(
            reverse("checkout"),
            {
                "customer_name": "Sam Shopper",
                "phone_number": "0712345678",
                "fulfilment_method": Order.Fulfilment.PICKUP,
                "payment_method": Order.PaymentMethod.CASH,
                "delivery_address": "",
                "delivery_location": "",
                "customer_notes": "",
            },
        )

        order = Order.objects.get(customer=self.user)
        self.assertRedirects(
            response,
            reverse("order_success", kwargs={"order_number": order.order_number}),
        )
        self.assertEqual(order.subtotal, Decimal("300.00"))
        self.assertEqual(order.total_amount, Decimal("300.00"))
        self.assertEqual(order.items.get().line_total, Decimal("300.00"))
        self.assertFalse(self.cart.items.exists())

        success_response = self.client.get(response.url)
        self.assertEqual(success_response.status_code, 200)
        self.assertContains(success_response, order.order_number)

    def test_delivery_fee_uses_selected_delivery_area(self):
        area = DeliveryArea.objects.create(
            name="Nyali",
            delivery_fee=Decimal("225.00"),
        )
        checkout_response = self.client.get(reverse("checkout"))
        self.assertContains(checkout_response, 'data-fee="225.00"')
        self.assertContains(checkout_response, "Nyali - KES 225.00")

        response = self.client.post(
            reverse("checkout"),
            {
                "customer_name": "Sam Shopper",
                "phone_number": "0712345678",
                "fulfilment_method": Order.Fulfilment.DELIVERY,
                "delivery_address": "12 Beach Road",
                "delivery_location": str(area.pk),
                "payment_method": Order.PaymentMethod.CASH,
                "customer_notes": "",
            },
        )

        order = Order.objects.get(customer=self.user)
        self.assertRedirects(
            response,
            reverse("order_success", kwargs={"order_number": order.order_number}),
        )
        self.assertEqual(order.delivery_location, area.name)
        self.assertEqual(order.delivery_fee, Decimal("225.00"))
        self.assertEqual(order.total_amount, Decimal("525.00"))

    def test_delivery_area_without_fee_is_not_available_at_checkout(self):
        area = DeliveryArea.objects.create(name="Unpriced Test Area")

        response = self.client.post(
            reverse("checkout"),
            {
                "customer_name": "Sam Shopper",
                "phone_number": "0712345678",
                "fulfilment_method": Order.Fulfilment.DELIVERY,
                "delivery_address": "12 Beach Road",
                "delivery_location": str(area.pk),
                "payment_method": Order.PaymentMethod.CASH,
                "customer_notes": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "No delivery areas have fees configured. Please contact the shop.",
        )
        self.assertFalse(Order.objects.filter(customer=self.user).exists())
