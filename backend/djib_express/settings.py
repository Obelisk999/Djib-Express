"""
Paramètres Django de Djib Express.

Ce qui a changé par rapport à la version d'origine :
  * plus aucun secret dans le code : SECRET_KEY, DEBUG, hôtes autorisés et base
    de données viennent de variables d'environnement (voir .env.example) ;
  * trois applications ajoutées à côté de accounts / transactions / admin_panel :
      fraud  : moteur de risque (règles versionnées + modèle ML), traçabilité ;
      intel  : veille sur les nouvelles fraudes, alimentée par l'agent IA ;
      api    : API REST v1 utilisée par l'application Flutter et par l'agent ;
  * le paquet partagé `fraudml` (dossier ml/) est importé tel quel : une seule
    définition des features, des règles et des modèles pour l'entraînement et
    pour le site (pas d'écart entraînement / production).
"""
import os
import sys
import warnings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent

# Le paquet ml/fraudml est installé (pip install -e ml) ou, à défaut, ajouté au chemin.
try:
    import fraudml  # noqa: F401
except ImportError:
    sys.path.insert(0, str(REPO_ROOT / "ml"))


def env(name, default=None, cast=str):
    val = os.environ.get(name, default)
    if cast is bool:
        return str(val).lower() in ("1", "true", "yes", "on")
    if cast is list:
        return [x.strip() for x in str(val).split(",") if x.strip()]
    return cast(val) if val is not None else None


SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
DEBUG = env("DJANGO_DEBUG", "true", bool)
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,10.0.2.2,testserver", list)
CSRF_TRUSTED_ORIGINS = env("DJANGO_CSRF_TRUSTED", "http://localhost:8000,http://127.0.0.1:8000", list)
# Render fournit le nom d'hôte public du service : on l'autorise sans le coder en dur.
_render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if _render_host:
    ALLOWED_HOSTS.append(_render_host)
    CSRF_TRUSTED_ORIGINS.append(f"https://{_render_host}")
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    # Applications d'origine
    "accounts",
    "transactions",
    "admin_panel",
    # Ajouts MLOps
    "fraud",
    "intel",
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "accounts.middleware.DeviceMiddleware",
]

ROOT_URLCONF = "djib_express.urls"
WSGI_APPLICATION = "djib_express.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "fraud.context.risk_context",
    ]},
}]

# SQLite en développement (comme à l'origine), PostgreSQL en Docker :
# DATABASE_URL=postgres://utilisateur:motdepasse@hote:5432/base
_db = os.environ.get("DATABASE_URL", "")
if _db.startswith("postgres"):
    from urllib.parse import urlparse
    u = urlparse(_db)
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": u.path[1:], "USER": u.username,
                             "PASSWORD": u.password, "HOST": u.hostname, "PORT": u.port or 5432}}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3",
                             "NAME": os.environ.get("SQLITE_PATH") or BASE_DIR / "db.sqlite3"}}

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Djibouti"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = os.environ.get("DJIB_MEDIA_ROOT") or BASE_DIR / "media"   # /tmp/media sur Render (conteneur non-root)
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/dashboard/"
LOGOUT_REDIRECT_URL = "/accounts/login/"

# Numéros de réception des dépôts affichés aux clients (un par wallet).
DEPOSIT_WALLETS = {
    "waafi": {"number": env("WALLET_WAAFI", "77 00 00 00"), "name": "Waafi"},
    "saba": {"number": env("WALLET_SABA", "66 00 00 00"), "name": "Saba"},
    "cac": {"number": env("WALLET_CAC", "88 00 00 00"), "name": "CAC Bank"},
    "dmoney": {"number": env("WALLET_DMONEY", "99 00 00 00"), "name": "D-Money"},
}
SUPPORT_NUMBER = env("SUPPORT_NUMBER", "77280597")

# ---------------------------------------------------------------- API (application Flutter)
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle",
                                 "rest_framework.throttling.UserRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"anon": "60/min", "user": "600/min"},
}
CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS", "http://localhost:8000", list)
CORS_ALLOW_HEADERS = ["authorization", "content-type", "x-device-id", "x-country", "x-csrftoken"]

# ---------------------------------------------------------------- Fraude / MLOps
FRAUD = {
    # "local"  = model-in-service : le modèle tourne dans Django
    # "remote" = model-as-a-service : appel HTTP au micro-service FastAPI (serving/)
    "SERVING_MODE": env("FRAUD_SERVING_MODE", "local"),
    "SERVING_URL": env("FRAUD_SERVING_URL", "http://localhost:8001"),
    "SERVING_TIMEOUT_S": float(env("FRAUD_SERVING_TIMEOUT", "0.8")),
    "MODEL_NAME": "djib-behavior",
    "AGENT_TOKEN": env("FRAUD_AGENT_TOKEN", "dev-agent-token"),
}

if not DEBUG:
    # false seulement pour une démo locale en http (téléphone sur le wifi, IP du PC)
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = env("DJANGO_SECURE_COOKIES", "true", bool)
    SECURE_CONTENT_TYPE_NOSNIFF = True
    STORAGES = {"staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
                "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"}}

LOGGING = {
    "version": 1, "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "loggers": {"fraud": {"handlers": ["console"], "level": "INFO"}},
}

# En développement, staticfiles/ n'existe pas encore (créé par collectstatic dans l'image Docker).
warnings.filterwarnings("ignore", message="No directory at")
