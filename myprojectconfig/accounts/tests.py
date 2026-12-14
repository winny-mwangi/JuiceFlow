from django.test import TestCase
from accounts.models import User


class UserModelTests(TestCase):
    def test_customer_role_is_default(self):
        user = User.objects.create_user(
            email="customer@example.com",
            password="testpassword123!",
            first_name="Customer",
            last_name="User",
        )

        self.assertEqual(user.role, User.Role.CUSTOMER)

    def test_password_is_hashed(self):
        user = User.objects.create_user(
            email="admin@example.com",
            password="testpassword123!"
        )

        self.assertTrue(
            user.check_password("testpassword123!")
        )
