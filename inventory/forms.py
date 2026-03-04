from django import forms

class SellProductForm(forms.Form):
    barcode = forms.CharField(
        max_length=100,
        label="Scan Product Barcode",
        widget=forms.TextInput(attrs={
            'autofocus': True,
            'placeholder': 'Scan barcode here',
        })
    )
    quantity = forms.IntegerField(
        min_value=1,
        initial=1,
        label="Quantity",
        widget=forms.NumberInput(attrs={'min': 1})
    )
