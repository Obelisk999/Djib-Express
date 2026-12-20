from django.urls import path

from . import views

urlpatterns = [
    path("auth/login/", views.login_view),
    path("auth/register/", views.register_view),
    path("auth/logout/", views.logout_view),
    path("me/", views.me),
    path("security/", views.security),
    path("security/password/", views.change_password),
    path("dashboard/", views.dashboard),
    path("transactions/", views.transactions),
    path("lookup/", views.lookup),
    path("risk/preview/", views.risk_preview, name="api-risk-preview"),
    path("transfers/", views.transfer),
    path("deposits/", views.deposits),
    path("withdrawals/", views.withdrawals),
    path("alerts/", views.my_alerts),
    path("rules/version/", views.rules_version),
    # Analystes
    path("risk/overview/", views.risk_overview),
    path("risk/cases/", views.cases),
    path("risk/cases/<int:pk>/resolve/", views.case_resolve),
    path("risk/intel/", views.intel_feed),
    path("risk/intel/<int:pk>/decision/", views.intel_decision),
    # Agent de veille (jeton de service)
    path("agent/intel/", views.agent_intel),
    path("agent/runs/", views.agent_run),
]
