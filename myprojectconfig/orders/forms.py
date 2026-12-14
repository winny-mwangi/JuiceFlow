from django import forms
from delivery.models import DeliveryArea

from .models import Order


class DeliveryAreaChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.name} - KES {obj.delivery_fee:.2f}"


class DeliveryAreaSelect(forms.Select):
    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )
        area = getattr(value, "instance", None)
        if area is not None:
            option["attrs"]["data-fee"] = str(area.delivery_fee)
        return option


class CheckoutForm(forms.ModelForm):
    delivery_location = DeliveryAreaChoiceField(
        queryset=DeliveryArea.objects.none(),
        required=False,
        empty_label="Select delivery area",
        widget=DeliveryAreaSelect(attrs={"class": "form-select"}),
        label="Delivery location",
    )

    class Meta:
        model = Order

        fields = [
            "customer_name",
            "phone_number",
            "fulfilment_method",
            "delivery_address",
            "delivery_location",
            "payment_method",
            "customer_notes",
        ]

        widgets = {
            "customer_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your full name"
            }),

            "phone_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. 0712345678"
            }),

            "fulfilment_method": forms.Select(attrs={
                "class": "form-select"
            }),

            "delivery_address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Enter your delivery address"
            }),

            "payment_method": forms.Select(attrs={
                "class": "form-select"
            }),

            "customer_notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Any special instructions?"
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["delivery_location"].queryset = DeliveryArea.objects.filter(
            is_active=True,
            delivery_fee__isnull=False,
        )

    def clean(self):
        cleaned_data = super().clean()

        fulfilment = cleaned_data.get("fulfilment_method")
        address = cleaned_data.get("delivery_address")
        location = cleaned_data.get("delivery_location")

        if fulfilment == Order.Fulfilment.DELIVERY:
            if not address:
                self.add_error(
                    "delivery_address",
                    "Please provide your delivery address."
                )

            if not location:
                configured_areas_exist = DeliveryArea.objects.filter(
                    is_active=True,
                    delivery_fee__isnull=False,
                ).exists()
                self.add_error(
                    "delivery_location",
                    (
                        "Please select your delivery location."
                        if configured_areas_exist
                        else (
                            "No delivery areas have fees configured. "
                            "Please contact the shop."
                        )
                    )
                )

        return cleaned_data