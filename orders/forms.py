"""Forms for the customer ordering flow."""

from django import forms


class TableSelectionForm(forms.Form):
    table_id = forms.IntegerField(widget=forms.HiddenInput)


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        max_length=100,
        label='Your Name',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Priya Sharma',
            'autocomplete': 'name',
            'class': 'form-input',
        }),
    )
    customer_phone = forms.CharField(
        max_length=20,
        required=False,
        label='Phone (optional)',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. 9800000000',
            'autocomplete': 'tel',
            'class': 'form-input',
        }),
    )
    note = forms.CharField(
        required=False,
        label='Order note',
        widget=forms.Textarea(attrs={
            'rows': 2,
            'placeholder': 'Allergy info, special requests…',
            'class': 'form-input',
        }),
    )

    def clean_customer_name(self):
        name = self.cleaned_data['customer_name'].strip()
        if not name:
            raise forms.ValidationError('Please enter your name.')
        return name

    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone', '').strip()
        # Allow empty; basic digit/space/+/- check if provided
        if phone and not all(c in '0123456789 +-()' for c in phone):
            raise forms.ValidationError('Enter a valid phone number.')
        return phone
