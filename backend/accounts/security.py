"""Journalisation des connexions et des appareils (partagé web + API)."""
from django.utils import timezone

from .middleware import client_ip
from .models import Device, LoginEvent


def record_login(request, email: str, user=None, success: bool = True) -> None:
    LoginEvent.objects.create(email=(email or "").lower(), user=user if success else None, success=success,
                              device_id=getattr(request, "device_id", ""), ip=client_ip(request),
                              country=getattr(request, "country", "DJ"), channel=getattr(request, "channel", "web"))
    if success and user is not None:
        dev, created = Device.objects.get_or_create(device_id=request.device_id, user=user,
                                                    defaults={"label": request.headers.get("User-Agent", "")[:120]})
        if not created:
            dev.last_seen = timezone.now()
            dev.save(update_fields=["last_seen"])
