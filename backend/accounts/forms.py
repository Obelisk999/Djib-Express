from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm

from .models import User


class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Mot de passe",
                                                                 "autocomplete": "new-password"}))
    password2 = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Confirmer le mot de passe",
                                                                  "autocomplete": "new-password"}))

    class Meta:
        model = User
        fields = ["full_name", "email", "phone", "address"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Nom complet", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "Email", "autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"placeholder": "Numéro de téléphone", "inputmode": "tel"}),
            "address": forms.Textarea(attrs={"placeholder": "Adresse complète", "rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Les mots de passe ne correspondent pas.")
        elif p1:
            # Ajout : mêmes exigences que le reste du site (8 caractères, pas uniquement des chiffres…)
            user = User(email=cleaned.get("email", ""), full_name=cleaned.get("full_name", ""))
            try:
                password_validation.validate_password(p1, user)
            except forms.ValidationError as e:
                self.add_error("password", e)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.EmailField(widget=forms.EmailInput(attrs={"placeholder": "Email", "autofocus": True,
                                                               "autocomplete": "email"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Mot de passe",
                                                                 "autocomplete": "current-password"}))
