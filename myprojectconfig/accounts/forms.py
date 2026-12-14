from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User
from django import forms

class CustomerRegistrationForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "email",
            "first_name",
            "last_name",
            "phone",
        )


class CustomUserCreationForm(CustomerRegistrationForm):
    class Meta(CustomerRegistrationForm.Meta):
        fields = CustomerRegistrationForm.Meta.fields + (
            "role",
            "is_staff",
            "is_superuser",
        )


class CustomUserChangeForm(UserChangeForm):

    class Meta:
        model = User
        fields = "__all__"
    fields = (
    "email",
    "first_name",
    "last_name",
    "phone",
    "role",
    "is_staff",
    "is_superuser",
    )
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.CUSTOMER  # Ensure the role is set to CUSTOMER
        if commit:
            user.save()
        return user