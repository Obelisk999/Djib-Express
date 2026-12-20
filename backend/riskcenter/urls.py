from django.urls import path

from . import views

app_name = "risk"
urlpatterns = [
    path("", views.overview, name="overview"),
    path("dossiers/", views.cases, name="cases"),
    path("dossiers/<int:pk>/", views.case_detail, name="case"),
    path("dossiers/<int:pk>/decision/", views.case_resolve, name="case_resolve"),
    path("clients/", views.users, name="users"),
    path("clients/<int:pk>/", views.user_detail, name="user"),
    path("paiements/", views.payments, name="payments"),
    path("regles/", views.rules, name="rules"),
    path("regles/<str:version>/", views.ruleset_yaml, name="ruleset"),
    path("modeles/", views.models_view, name="models"),
    path("monitoring/", views.monitor, name="monitoring"),
    path("veille/", views.intel, name="intel"),
    path("simulation/", views.simulate, name="simulate"),
]
