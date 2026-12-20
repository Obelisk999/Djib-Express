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
        if not header and not cookie:
            response.set_cookie(COOKIE, request.device_id, max_age=3600 * 24 * 730, httponly=True, samesite="Lax")
        return response


def client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    return fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR")
