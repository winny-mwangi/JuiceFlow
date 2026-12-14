from decimal import Decimal

from django.test import TestCase

from accounts.models import User
from orders.models import Order, OrderItem
from products.models import Category, Product, ProductSize

from .models import ProductStock, ProductStockMovement
from .services import deduct_order_stock, restore_order_stock


class OrderStockServiceTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(
            email="staff@example.com",
            password="test-password-123",
        )
        category = Category.objects.create(name="Juice")
        product = Product.objects.create(
            name="Orange Juice",
            slug="orange-juice",
            category=category,
            description="Fresh orange juice",
        )
        product_size = ProductSize.objects.create(
            product=product,
            size=ProductSize.SizeChoices.SMALL,
            price=Decimal("150.00"),
        )
        self.order = Order.objects.create(
            customer=user,
            fulfilment_method=Order.Fulfilment.PICKUP,
            payment_method=Order.PaymentMethod.CASH,
            customer_name="Sam Shopper",
            phone_number="0712345678",
        )
        self.order_item = OrderItem.objects.create(
            order=self.order,
            product_name="Orange Juice",
            product_size=product_size,
            unit_price=Decimal("150.00"),
            quantity=2,
            line_total=Decimal("300.00"),
        )
        self.stock = ProductStock.objects.create(
            product_size=product_size,
            quantity=5,
        )

    def test_deduct_and_restore_stock_once_per_order_item(self):
        deduct_order_stock(self.order)
        deduct_order_stock(self.order)

        self.stock.refresh_from_db()
        self.order_item.refresh_from_db()
        self.assertEqual(self.stock.quantity, 3)
        self.assertTrue(self.order_item.stock_deducted)
        self.assertEqual(
            ProductStockMovement.objects.filter(
                order=self.order,
                movement_type=ProductStockMovement.MovementType.SALE,
            ).count(),
            1,
        )

        restore_order_stock(self.order)
        restore_order_stock(self.order)

        self.stock.refresh_from_db()
        self.order_item.refresh_from_db()
        self.assertEqual(self.stock.quantity, 5)
        self.assertTrue(self.order_item.stock_restored)
        self.assertEqual(
            ProductStockMovement.objects.filter(
                order=self.order,
                movement_type=ProductStockMovement.MovementType.RETURN,
            ).count(),
            1,
        )
