from django import forms

from .models import PLATFORMS, DepositRequest


class TransferForm(forms.Form):
    recipient_id = forms.CharField(label="Identifiant du destinataire", max_length=12,
                                   widget=forms.TextInput(attrs={"placeholder": "Djib12345", "autocomplete": "off"}))
    amount = forms.DecimalField(label="Montant", min_value=100, max_value=5_000_000, decimal_places=0,
                                widget=forms.NumberInput(attrs={"placeholder": "0", "inputmode": "numeric"}))
    description = forms.CharField(label="Motif (facultatif)", max_length=140, required=False,
                                  widget=forms.TextInput(attrs={"placeholder": "Loyer, famille, courses…"}))


class DepositForm(forms.ModelForm):
    class Meta:
        model = DepositRequest
        fields = ["platform", "amount", "sender_number", "proof"]
        labels = {"platform": "Depuis", "amount": "Montant envoyé", "sender_number": "Numéro qui a envoyé l'argent",
                  "proof": "Capture du reçu"}
        widgets = {"platform": forms.RadioSelect, "amount": forms.NumberInput(attrs={"inputmode": "numeric"})}


class WithdrawForm(forms.Form):
    platform = forms.ChoiceField(label="Vers", choices=PLATFORMS, widget=forms.RadioSelect)
    amount = forms.DecimalField(label="Montant", min_value=500, decimal_places=0,
                                widget=forms.NumberInput(attrs={"inputmode": "numeric"}))
    number = forms.CharField(label="Numéro qui recevra l'argent", max_length=20)
