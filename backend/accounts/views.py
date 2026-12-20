from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegisterForm
from .models import LoginEvent
from .security import record_login


def _home(user):
    return "admin_dashboard" if user.is_controller else "user_dashboard"


def landing(request):
    if request.user.is_authenticated:
        return redirect(_home(request.user))
    return render(request, "landing.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("user_dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        record_login(request, user.email, user, True)
        messages.success(request, f"Bienvenue {user.full_name} ! Votre ID Djib Express est : {user.djib_id}")
        return redirect("user_dashboard")
    return render(request, "accounts/register.html", {"form": form})


def user_login(request):
    if request.user.is_authenticated:
        return redirect(_home(request.user))
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST":
        email = (request.POST.get("username") or "").lower()
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            record_login(request, email, user, True)
            nxt = request.GET.get("next")
            if nxt and url_has_allowed_host_and_scheme(nxt, {request.get_host()}):
                return redirect(nxt)
            return redirect(_home(user))
        # Ajout : les échecs sont journalisés (règle « échecs de connexion en série »).
        record_login(request, email, None, False)
        messages.error(request, "Email ou mot de passe incorrect.")
    return render(request, "accounts/login.html", {"form": form})


@require_POST
def user_logout(request):
    logout(request)
    return redirect("landing")


@login_required
def profile(request):
    """Profil et sécurité : appareils connus, dernières connexions, changement de mot de passe."""
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Mot de passe modifié. Par sécurité, les gros transferts vers de nouveaux "
                                  "destinataires seront vérifiés pendant 24 h.")
        return redirect("profile")
    return render(request, "accounts/profile.html", {
        "form": form,
        "devices": request.user.devices.order_by("-last_seen"),
        "logins": LoginEvent.objects.filter(email=request.user.email)[:12],
        "current_device": request.device_id,
    })
