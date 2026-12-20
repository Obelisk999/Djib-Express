"""
Traçabilité des décisions de risque (principe CACE + IA à haut risque).

  RiskAssessment : UNE ligne par décision, avec les features, les scores, les
                   règles déclenchées, les versions de règles et de modèle,
                   le score SHADOW du challenger et la latence → audit complet.
  (le dossier d'enquête est l'AnomalyAlert d'origine, dans transactions/ :
   le verdict de l'administrateur sert d'étiquette pour le ré-entraînement)
  Watchlist      : comptes confirmés frauduleux (règle R13).
  RuleSetVersion : historique versionné des règles actives (rollback possible).
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class RiskAssessment(models.Model):
    DECISIONS = [("allow", "Autorisée"), ("review", "Revue"), ("hold", "Gelée"), ("block", "Refusée")]
    transaction = models.OneToOneField("transactions.Transaction", null=True, blank=True, on_delete=models.CASCADE,
                                       related_name="risk")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="risk_assessments")
    tx_type = models.CharField(max_length=12)
    amount = models.DecimalField(max_digits=15, decimal_places=0)
    score = models.FloatField()
    rule_score = models.FloatField()
    ml_score = models.FloatField()
    decision = models.CharField(max_length=8, choices=DECISIONS, db_index=True)
    hits = models.JSONField(default=list)
    features = models.JSONField(default=dict)
    rules_version = models.CharField(max_length=40)
    model_version = models.CharField(max_length=60)
    shadow_score = models.FloatField(null=True, blank=True)
    shadow_version = models.CharField(max_length=60, blank=True)
    serving_mode = models.CharField(max_length=10, default="local")
    latency_ms = models.FloatField(default=0)
    is_preview = models.BooleanField(default=False, help_text="Simulation (aperçu en direct), pas une vraie opération")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def score_pct(self):
        return round(self.score * 100)



class Watchlist(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watch")
    reason = models.CharField(max_length=255)
    added_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)


class RuleSetVersion(models.Model):
    SOURCES = [("file", "Fichier du dépôt"), ("analyst", "Analyste"), ("agent", "Agent IA de veille")]
    version = models.CharField(max_length=40, unique=True)
    yaml_text = models.TextField()
    source = models.CharField(max_length=10, choices=SOURCES, default="file")
    is_active = models.BooleanField(default=False, db_index=True)
    changelog = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.version
