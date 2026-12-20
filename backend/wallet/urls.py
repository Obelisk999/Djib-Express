from django.urls import path

from . import views

app_name = "wallet"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("envoyer/", views.transfer, name="transfer"),
    path("recu/<str:ref>/", views.receipt, name="receipt"),
    path("deposer/", views.deposit, name="deposit"),
    path("retirer/", views.withdraw, name="withdraw"),
    path("historique/", views.history, name="history"),
    path("alertes/", views.alerts, name="alerts"),
]
