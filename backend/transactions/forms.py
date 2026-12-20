from django import forms

from .models import DepositRequest, WithdrawalRequest


class TransferForm(forms.Form):
    recipient_id = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={'placeholder': 'Ex: Djib12345'}),
        label='ID du destinataire'
    )
    amount = forms.DecimalField(
        max_digits=15, decimal_places=2, min_value=1,
        widget=forms.NumberInput(attrs={'placeholder': 'Montant en Fdj'}),
        label='Montant (Fdj)'
    )
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'placeholder': 'Description (optionnelle)', 'rows': 2}),
        label='Description'
    )


class DepositForm(forms.ModelForm):
    screenshot = forms.ImageField(label="Capture d'écran du transfert",
                                  widget=forms.FileInput(attrs={"accept": "image/*"}))

    class Meta:
        model = DepositRequest
        fields = ['amount', 'platform', 'sender_number', 'screenshot']
        widgets = {
            'amount': forms.NumberInput(attrs={'placeholder': 'Montant envoyé en Fdj'}),
            'platform': forms.Select(attrs={'class': 'form-select'}),
            'sender_number': forms.TextInput(attrs={'placeholder': 'Votre numéro expéditeur'}),
            'screenshot': forms.FileInput(attrs={'accept': 'image/*'}),
        }
        labels = {
            'amount': 'Montant (Fdj)',
            'platform': 'Plateforme utilisée',
            'sender_number': 'Numéro expéditeur',
            'screenshot': 'Capture d\'écran du transfert',
        }


class WithdrawalForm(forms.ModelForm):
    class Meta:
        model = WithdrawalRequest
        fields = ['amount', 'platform', 'receiver_number']
        widgets = {
            'amount': forms.NumberInput(attrs={'placeholder': 'Montant à retirer en Fdj'}),
            'platform': forms.Select(attrs={'class': 'form-select'}),
            'receiver_number': forms.TextInput(attrs={'placeholder': 'Numéro pour recevoir l\'argent'}),
        }
        labels = {
            'amount': 'Montant à retirer (Fdj)',
            'platform': 'Plateforme de réception',
            'receiver_number': 'Numéro de réception',
        }


def _positive(form):
    amount = form.cleaned_data.get("amount")
    if amount is not None and amount <= 0:
        raise forms.ValidationError("Le montant doit être supérieur à 0.")
    return amount


DepositForm.clean_amount = _positive
WithdrawalForm.clean_amount = _positive
