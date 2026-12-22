from django.urls import path

from . import views

urlpatterns = [
    # Pages d'origine
    path("", views.admin_dashboard, name="admin_dashboard"),
    path("deposits/", views.manage_deposits, name="manage_deposits"),
    path("deposits/<int:pk>/process/", views.process_deposit, name="process_deposit"),
    path("withdrawals/", views.manage_withdrawals, name="manage_withdrawals"),
    path("withdrawals/<int:pk>/process/", views.process_withdrawal, name="process_withdrawal"),
    path("users/", views.manage_users, name="manage_users"),
    path("users/<int:pk>/", views.user_detail, name="user_detail"),
    path("alerts/", views.manage_alerts, name="manage_alerts"),
    path("transactions/", views.all_transactions, name="all_transactions"),
    # Ajouts : enquête et MLOps
    path("alerts/<int:pk>/", views.alert_detail, name="alert_detail"),
    path("alerts/<int:pk>/decision/", views.alert_decision, name="alert_decision"),
    path("rules/", views.rules, name="rules"),
    path("rules/<str:version>/", views.ruleset_yaml, name="ruleset_yaml"),
    path("models/", views.models_view, name="models"),
    path("monitoring/", views.monitoring_view, name="monitoring"),
    path("intel/", views.intel, name="intel"),
    path("simulate/", views.simulate, name="simulate"),
    # Pilotage MLOps
    path("live/", views.live, name="live"),
    path("live/feed.json", views.live_feed, name="live_feed"),
    path("governance/", views.governance, name="governance"),
    path("reproducibility/", views.reproducibility, name="reproducibility"),
    path("models/metrics/", views.models_metrics, name="models_metrics"),
]
