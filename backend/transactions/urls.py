from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="user_dashboard"),
    path("transfer/", views.transfer, name="transfer"),
    path("receipt/<str:ref>/", views.receipt, name="receipt"),
    path("deposit/", views.deposit, name="deposit"),
    path("withdraw/", views.withdraw, name="withdraw"),
    path("history/", views.transaction_history, name="transaction_history"),
    path("my-deposits/", views.my_deposits, name="my_deposits"),
    path("my-withdrawals/", views.my_withdrawals, name="my_withdrawals"),
    path("alerts/", views.my_alerts, name="my_alerts"),
]
