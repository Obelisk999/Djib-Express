from django.urls import path

from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("inscription/", views.register, name="register"),
    path("connexion/", views.user_login, name="login"),
    path("deconnexion/", views.user_logout, name="logout"),
    path("espace/securite/", views.security, name="security"),
]
