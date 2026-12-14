from django import forms
from .models import (Ingredient, IngredientBatch, IngredientWastage, ProductStock, Recipe)
from django.forms import inlineformset_factory
from .models import (Supplier, IngredientPurchase, IngredientPurchaseItem)
from .models import (
    Recipe,
    RecipeIngredient,
    FinishedProductWastage,
    ProductionBatch,
)
class ProductionForm(forms.Form):

    recipe = forms.ModelChoiceField(
        queryset=Recipe.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-select"})
    )

    product_stock = forms.ModelChoiceField(
        queryset=ProductStock.objects.select_related(
            "product_size__product"
        ).all(),
        label="Finished Product Stock",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    quantity = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Enter number of bottles"
        })
    )

    expiry_date = forms.DateField(
        widget=forms.DateInput(attrs={
            "class": "form-control",
            "type": "date"
        })
    )

    note = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Optional production notes"
        })
    )

    def clean(self):
        cleaned_data = super().clean()

        recipe = cleaned_data.get("recipe")
        product_stock = cleaned_data.get("product_stock")

        if recipe and product_stock:
            if recipe.product_size_id != product_stock.product_size_id:
                raise forms.ValidationError(
                    "The selected stock does not match the selected recipe."
                )

        return cleaned_data

class IngredientMovementForm(forms.Form):

    MOVEMENT_CHOICES = [
        ("PURCHASE", "Receive Purchased Stock"),
        ("WASTE", "Record Wastage"),
    ]

    ingredient = forms.ModelChoiceField(
        queryset=Ingredient.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-select"})
    )

    movement_type = forms.ChoiceField(
        choices=MOVEMENT_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"})
    )

    quantity = forms.DecimalField(
        min_value=0.001,
        max_digits=12,
        decimal_places=3,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "step": "0.001",
            "placeholder": "Enter quantity"
        })
    )

    note = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 2,
            "placeholder": "Optional notes"
        })
    )

class FinishedStockMovementForm(forms.Form):

    MOVEMENT_CHOICES = [
        ("INCREASE", "Increase Stock"),
        ("WASTE", "Record Wastage"),
    ]

    product_stock = forms.ModelChoiceField(
        queryset=ProductStock.objects.select_related(
            "product_size__product"
        ).all(),
        label="Finished Product",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    movement_type = forms.ChoiceField(
        choices=MOVEMENT_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"})
    )

    quantity = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Enter quantity"
        })
    )

    note = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 2,
            "placeholder": "Explain the reason for this movement"
        })
    )


class IngredientWastageForm(forms.Form):

    batch = forms.ModelChoiceField(
        queryset=IngredientBatch.objects.none(),
        label="Ingredient Batch"
    )

    quantity = forms.DecimalField(
        max_digits=12,
        decimal_places=3,
        min_value=0.001
    )

    reason = forms.ChoiceField(
        choices=IngredientWastage.Reason.choices
    )

    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "Additional details about the wastage..."
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["batch"].queryset = (
            IngredientBatch.objects
            .filter(remaining_quantity__gt=0)
            .select_related("ingredient")
            .order_by("expiry_date", "received_at")
        )

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = [
            "name",
            "contact_person",
            "phone",
            "email",
            "address",
            "is_active",
        ]


class IngredientPurchaseForm(forms.ModelForm):
    class Meta:
        model = IngredientPurchase
        fields = [
            "supplier",
            "reference_number",
            "purchase_date",
            "notes",
        ]

        widgets = {
            "purchase_date": forms.DateInput(
                attrs={"type": "date"}
            ),
        }


IngredientPurchaseItemFormSet = inlineformset_factory(
    IngredientPurchase,
    IngredientPurchaseItem,
    fields=["ingredient", "quantity", "unit_cost"],
    extra=3,
    can_delete=True,
)
class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = [
            "name",
            "product_size",
            "output_quantity",
            "preparation_instructions",
            "is_active",
        ]


RecipeIngredientFormSet = inlineformset_factory(
    Recipe,
    RecipeIngredient,
    fields=["ingredient", "quantity_required"],
    extra=3,
    can_delete=True,
)
class ProductionForm(forms.Form):
    recipe = forms.ModelChoiceField(
        queryset=Recipe.objects.filter(is_active=True),
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    quantity = forms.IntegerField(
        min_value=1,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Number of units to produce"
        })
    )

    expiry_date = forms.DateField(
        widget=forms.DateInput(attrs={
            "type": "date",
            "class": "form-control"
        })
    )

    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3
        })
    )
class ProductionPlanningForm(forms.Form):
    recipe = forms.ModelChoiceField(
        queryset=Recipe.objects.filter(is_active=True),
        label="Select Juice Recipe",
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    quantity = forms.IntegerField(
        min_value=1,
        label="Number of Units",
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Enter production quantity"
        })
    )
class FinishedProductWastageForm(forms.ModelForm):

    class Meta:
        model = FinishedProductWastage

        fields = [
            "production_batch",
            "quantity",
            "reason",
            "notes",
        ]

        widgets = {
            "notes": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Explain why the juice is being discarded..."
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["production_batch"].queryset = (
            ProductionBatch.objects
            .select_related("product_stock")
            .order_by("-production_date")
        )