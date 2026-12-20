"""
Veille sur les nouvelles méthodes de fraude (alimentée par l'agent IA, agent/).

Cycle de vie d'une menace :
  new ──► analysed ──► proposed (règle candidate + backtest) ──► published (règle active)
                                                     └────────► rejected (par un analyste)
"""
from django.conf import settings
from django.db import models


class ThreatIntel(models.Model):
    STATUS = [("new", "Nouvelle"), ("analysed", "Analysée"), ("proposed", "Règle proposée"),
              ("published", "Règle publiée"), ("rejected", "Rejetée"), ("irrelevant", "Hors périmètre")]
    SEVERITY = [("low", "Faible"), ("medium", "Moyenne"), ("high", "Élevée"), ("critical", "Critique")]

    fingerprint = models.CharField(max_length=64, unique=True)
    title = models.CharField(max_length=300)
    url = models.URLField(max_length=500, blank=True)
    source = models.CharField(max_length=120)
    published_at = models.DateTimeField(null=True, blank=True)
    summary = models.TextField(blank=True)
    technique = models.CharField(max_length=120, blank=True, help_text="Nom de la méthode de fraude")
    category = models.CharField(max_length=40, blank=True)
    severity = models.CharField(max_length=10, choices=SEVERITY, default="medium")
    relevance = models.FloatField(default=0, help_text="Pertinence pour le mobile money djiboutien (0-1)")
    indicators = models.JSONField(default=list, blank=True)
    proposed_rule = models.JSONField(null=True, blank=True)
    backtest = models.JSONField(null=True, blank=True)
    analysis_engine = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="new", db_index=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Menace (veille)"

    def __str__(self):
        return self.title


class AgentRun(models.Model):
    """Journal d'exécution de l'agent (monitoring de l'agent lui-même)."""
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    fetched = models.PositiveIntegerField(default=0)
    new_items = models.PositiveIntegerField(default=0)
    proposals = models.PositiveIntegerField(default=0)
    published = models.PositiveIntegerField(default=0)
    engine = models.CharField(max_length=60, blank=True)
    log = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]
