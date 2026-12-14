from django import forms
from decimal import Decimal


class POSSaleForm(forms.Form):

    payment_method = forms.ChoiceField(
        choices=[("CASH", "Cash")],
        widget=forms.Select(attrs={"class": "form-select"})
    )

    amount_received = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Amount received"
        })
    )

    discount = forms.DecimalField(
        required=False,
        initial=0,
        min_value=Decimal("0.00"),
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Discount"
        })
    )

    customer_id = forms.IntegerField(
        required=False,
        widget=forms.HiddenInput()
    )