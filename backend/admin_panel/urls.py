from django.urls import path
from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('deposits/', views.manage_deposits, name='manage_deposits'),
    path('deposits/<int:pk>/process/', views.process_deposit, name='process_deposit'),
    path('withdrawals/', views.manage_withdrawals, name='manage_withdrawals'),
    path('withdrawals/<int:pk>/process/', views.process_withdrawal, name='process_withdrawal'),
    path('users/', views.manage_users, name='manage_users'),
    path('users/<int:pk>/', views.user_detail, name='user_detail'),
    path('alerts/', views.manage_alerts, name='manage_alerts'),
    path('transactions/', views.all_transactions, name='all_transactions'),
]
