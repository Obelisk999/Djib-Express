import os
import sys
import threading

from django.apps import AppConfig


class FraudConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "fraud"
    verbose_name = "Fraude"

    def ready(self):
        """Préchauffage : charger règles + modèles (≈ 4 s) dès le démarrage du serveur,
        pas lors du premier transfert d'un client. Ignoré pour migrate, tests, shell…"""
        serving = "runserver" in sys.argv or os.environ.get("SERVER_SOFTWARE", "").startswith("gunicorn")
        if serving and os.environ.get("FRAUD_WARMUP", "1") == "1":
            def warm():
                from .services import get_scorer
                get_scorer()
            threading.Thread(target=warm, daemon=True, name="fraud-warmup").start()
