from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegisterForm
from .models import LoginEvent
from .security import record_login


def _home_for(user):
    return "risk:overview" if (user.is_analyst or user.is_staff) else "wallet:dashboard"


def landing(request):
    if request.user.is_authenticated:
        return redirect(_home_for(request.user))
    return render(request, "landing.html")


def register(request):
    if request.user.is_authenticated:
        return redirect(_home_for(request.user))
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        record_login(request, user.email, user, True)
        messages.success(request, f"Bienvenue {user.first_name}. Votre identifiant Djib Express est {user.djib_id}.")
        return redirect("wallet:dashboard")
    return render(request, "auth/register.html", {"form": form})


def user_login(request):
    if request.user.is_authenticated:
        return redirect(_home_for(request.user))
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].lower()
        user = authenticate(request, email=email, password=form.cleaned_data["password"])
        record_login(request, email, user, user is not None)      # les échecs nourrissent la règle R16
        if user is None:
            form.add_error(None, "E-mail ou mot de passe incorrect.")
        else:
            login(request, user)
            return redirect(request.GET.get("next") or _home_for(user))
    return render(request, "auth/login.html", {"form": form})


@require_POST
def user_logout(request):
    logout(request)
    return redirect("landing")


@login_required
def security(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Mot de passe modifié. Par sécurité, les gros transferts vers de nouveaux "
                                  "destinataires seront vérifiés pendant 24 h.")
        return redirect("security")
    ctx = {"form": form, "devices": request.user.devices.order_by("-last_seen"),
           "logins": LoginEvent.objects.filter(email=request.user.email)[:12],
           "current_device": request.device_id}
    return render(request, "client/security.html", ctx)
