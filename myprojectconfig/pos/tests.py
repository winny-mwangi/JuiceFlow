from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from inventory.models import ProductStock
from products.models import Category, Product, ProductSize

from .models import Sale


class POSSaleHistoryTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.cashier = user_model.objects.create_user(
            email="cashier@example.com",
            password="test-password",
            role=user_model.Role.CASHIER,
        )
        category = Category.objects.create(name="Juice")
        product = Product.objects.create(
            name="Orange Juice",
            category=category,
            description="Fresh orange juice",
        )
        self.size = ProductSize.objects.create(
            product=product,
            size=ProductSize.SizeChoices.SMALL,
            price=Decimal("150.00"),
        )
        ProductStock.objects.create(product_size=self.size, quantity=5)

    def test_completed_sale_appears_in_sales_history(self):
        self.client.force_login(self.cashier)

        response = self.client.post(
            reverse("pos:new_sale"),
            {
                "product_size_id": str(self.size.pk),
                "quantity": "1",
                "payment_method": "CASH",
                "amount_received": "200.00",
                "discount": "0.00",
            },
        )

        sale = Sale.objects.get()
        self.assertRedirects(
            response,
            reverse("pos:receipt", args=[sale.sale_number]),
            fetch_redirect_response=False,
        )

        history_response = self.client.get(reverse("pos:sales_history"))
        self.assertContains(history_response, sale.sale_number)

    def test_invalid_sale_redirects_without_losing_cart_or_amount(self):
        self.client.force_login(self.cashier)

        response = self.client.post(
            reverse("pos:new_sale"),
            {
                "product_size_id": str(self.size.pk),
                "quantity": "1",
                "payment_method": "CASH",
                "amount_received": "0",
                "discount": "0.00",
            },
        )

        self.assertRedirects(
            response,
            reverse("pos:new_sale"),
            fetch_redirect_response=False,
        )
        self.assertFalse(Sale.objects.exists())

        form_response = self.client.get(reverse("pos:new_sale"))
        self.assertContains(form_response, "amount_received")
        self.assertContains(form_response, "Orange Juice")
        self.assertContains(form_response, 'value="0"')

    def test_business_validation_error_preserves_sale_for_correction(self):
        self.client.force_login(self.cashier)

        response = self.client.post(
            reverse("pos:new_sale"),
            {
                "product_size_id": str(self.size.pk),
                "quantity": "1",
                "payment_method": "CASH",
                "amount_received": "100.00",
                "discount": "0.00",
            },
        )

        self.assertRedirects(
            response,
            reverse("pos:new_sale"),
            fetch_redirect_response=False,
        )
        self.assertFalse(Sale.objects.exists())

        form_response = self.client.get(reverse("pos:new_sale"))
        self.assertContains(form_response, "Amount received is less than the sale total.")
        self.assertContains(form_response, "Orange Juice")
        self.assertContains(form_response, 'value="100.00"')
