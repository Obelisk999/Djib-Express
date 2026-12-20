from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import RegisterForm, LoginForm
from .models import User


def landing(request):
    if request.user.is_authenticated:
        if request.user.is_admin or request.user.is_staff:
            return redirect('admin_dashboard')
        return redirect('user_dashboard')
    return render(request, 'landing_new.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('user_dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Bienvenue {user.full_name}! Votre ID Djib Express est: {user.djib_id}')
            return redirect('user_dashboard')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


def user_login(request):
    if request.user.is_authenticated:
        if request.user.is_admin or request.user.is_staff:
            return redirect('admin_dashboard')
        return redirect('user_dashboard')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if user.is_admin or user.is_staff:
                return redirect('admin_dashboard')
            return redirect('user_dashboard')
        else:
            messages.error(request, 'Email ou mot de passe incorrect.')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})


def user_logout(request):
    logout(request)
    return redirect('landing')


@login_required
def profile(request):
    return render(request, 'accounts/profile.html', {'user': request.user})
