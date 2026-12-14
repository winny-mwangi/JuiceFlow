from django import forms
from django.contrib.auth import get_user_model
from .models import DeliveryAssignment

User = get_user_model()


class DeliveryAssignmentForm(forms.ModelForm):

    class Meta:
        model = DeliveryAssignment
        fields = ["order", "assigned_to", "delivery_notes"]

        widgets = {
            "order": forms.Select(attrs={
                "class": "form-select"
            }),
            "assigned_to": forms.Select(attrs={
                "class": "form-select"
            }),
            "delivery_notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        from orders.models import Order

        self.fields["order"].queryset = Order.objects.filter(
            fulfilment_method=Order.Fulfilment.DELIVERY,
            status__in=[
                Order.Status.CONFIRMED,
                Order.Status.PROCESSING,
                Order.Status.READY,
            ]
        )

        self.fields["assigned_to"].queryset = User.objects.filter(
            role=User.Role.DELIVERY,
            is_active=True
        )