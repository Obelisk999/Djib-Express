"""
Identifie l'appareil de chaque requête :
  * web    : cookie `dx_device` posé à la première visite (UUID aléatoire) ;
  * mobile : en-tête `X-Device-Id` envoyé par l'app Flutter.
Le pays vient de l'en-tête `X-Country` (posé par le reverse-proxy / GeoIP en
production ; simulable en démo). Ces signaux alimentent les règles ATO.
"""
import uuid

COOKIE = "dx_device"


class DeviceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        header = request.headers.get("X-Device-Id")
        cookie = request.COOKIES.get(COOKIE)
        request.device_id = (header or cookie or f"web-{uuid.uuid4().hex[:16]}")[:64]
        request.channel = "app" if header else "web"
        request.country = (request.headers.get("X-Country") or "DJ")[:2].upper()
        response = self.get_response(request)
        _touch_presence(request)
        if not header and not cookie:
            response.set_cookie(COOKIE, request.device_id, max_age=3600 * 24 * 730, httponly=True, samesite="Lax")
        return response


PRESENCE_EVERY_S = 20   # au plus une écriture toutes les 20 s par utilisateur


def _touch_presence(request):
    """Met à jour last_seen (présence en temps réel) sans écrire à chaque requête."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated or request.path.startswith(("/static/", "/media/")):
        return
    from django.contrib.auth import get_user_model
    from django.utils import timezone
    now = timezone.now()
    if user.last_seen and (now - user.last_seen).total_seconds() < PRESENCE_EVERY_S:
        return
    # request.user est un SimpleLazyObject : on passe par le modèle, pas par type(user)
    get_user_model().objects.filter(pk=user.pk).update(last_seen=now, last_channel=request.channel,
                                                       last_path=request.path[:120])


def client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR")
