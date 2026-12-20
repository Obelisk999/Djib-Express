"""
Traçabilité des décisions de risque (principe CACE + IA à haut risque).

  RiskAssessment : UNE ligne par décision, avec les features, les scores, les
                   règles déclenchées, les versions de règles et de modèle,
                   le score SHADOW du challenger et la latence → audit complet.
  FraudCase      : file de revue des analystes (humain dans la boucle).
                   Leur verdict (fraude / faux positif) sert de LABEL pour
                   le ré-entraînement (boucle de feedback, slide 32).
  Watchlist      : comptes confirmés frauduleux (règle R13).
  RuleSetVersion : historique versionné des règles actives (rollback possible).
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class RiskAssessment(models.Model):
    DECISIONS = [("allow", "Autorisée"), ("review", "Revue"), ("hold", "Gelée"), ("block", "Refusée")]
    transaction = models.OneToOneField("wallet.Transaction", null=True, blank=True, on_delete=models.CASCADE,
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


class FraudCase(models.Model):
    STATUS = [("open", "À traiter"), ("confirmed", "Fraude confirmée"), ("false_positive", "Faux positif"),
              ("escalated", "Escaladé")]
    PRIORITY = [(1, "Basse"), (2, "Moyenne"), (3, "Haute"), (4, "Critique")]
    assessment = models.OneToOneField(RiskAssessment, on_delete=models.CASCADE, related_name="case")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="fraud_cases")
    status = models.CharField(max_length=16, choices=STATUS, default="open", db_index=True)
    priority = models.PositiveSmallIntegerField(choices=PRIORITY, default=2)
    analyst = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="handled_cases")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["status", "-priority", "-created_at"]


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
