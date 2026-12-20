def risk_context(request):
    """Compteurs affichés dans la navigation du centre de risque."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated and (user.is_analyst or user.is_staff)):
        return {}
    from intel.models import ThreatIntel

    from .models import FraudCase
    return {
        "nav_open_cases": FraudCase.objects.filter(status="open").count(),
        "nav_new_intel": ThreatIntel.objects.filter(status="proposed").count(),
    }
