from django import forms
from django.contrib.auth import password_validation

from .models import User


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                               help_text="8 caractères minimum, pas uniquement des chiffres.")
    password2 = forms.CharField(label="Confirmez le mot de passe", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    class Meta:
        model = User
        fields = ["full_name", "email", "phone"]
        labels = {"full_name": "Nom complet", "email": "Adresse e-mail", "phone": "Téléphone"}
        widgets = {"phone": forms.TextInput(attrs={"placeholder": "77 12 34 56", "inputmode": "tel"}),
                   "full_name": forms.TextInput(attrs={"autocomplete": "name"})}

    def clean(self):
        data = super().clean()
        if data.get("password") != data.get("password2"):
            self.add_error("password2", "Les deux mots de passe ne correspondent pas.")
        elif data.get("password"):
            password_validation.validate_password(data["password"])
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(label="Adresse e-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}))
    password = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
