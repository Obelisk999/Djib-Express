from django.conf import settings


def risk_context(request):
    """
    Variables communes à toutes les pages : numéro du support, et pour les
    administrateurs les compteurs de la navigation (alertes ouvertes, règles
    proposées par l'agent de veille).
    """
    ctx = {"support_number": settings.SUPPORT_NUMBER}
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated and user.is_controller):
        return ctx
    from intel.models import ThreatIntel
    from transactions.models import AnomalyAlert
    ctx["nav_open_alerts"] = AnomalyAlert.objects.filter(status="open").count()
    ctx["nav_new_intel"] = ThreatIntel.objects.filter(status="proposed").count()
    return ctx
