"""
Opérations Djib Express : transferts, dépôts, retraits et alertes IA.

Les quatre modèles d'origine sont conservés. Ajouts :
  * Transaction.status    : décision du moteur de risque, prise AVANT de
                            bouger l'argent (effectué, en vérification, refusé…) ;
  * Transaction.reference : référence lisible pour le reçu et le support ;
  * appareil, canal (web / app) et pays de l'opération (règles de prise de contrôle) ;
  * AnomalyAlert devient un vrai dossier d'enquête : statut, priorité, analyste,
    notes, et lien vers l'évaluation complète (RiskAssessment). Le verdict de
    l'analyste (fraude / faux positif) sert d'étiquette pour ré-entraîner le modèle.
"""
import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

PLATFORM_CHOICES = [
    ("waafi", "Waafi"),
    ("saba", "Saba"),
    ("cac", "CAC"),
    ("dmoney", "D-Money"),
]

STATUS_CHOICES = [
    ("pending", "En attente"),
    ("approved", "Approuvé"),
    ("rejected", "Refusé"),
]

TRANSACTION_TYPES = [
    ("transfer", "Transfert"),
    ("deposit", "Dépôt"),
    ("withdrawal", "Retrait"),
]

TX_STATUS = [
    ("completed", "Effectué"),
    ("held", "En vérification"),          # fonds réservés, un analyste vérifie
    ("rejected", "Refusé"),               # bloqué par le moteur : rien n'a bougé
    ("reversed", "Annulé et remboursé"),  # annulé, montant rendu
    ("frozen", "Fonds bloqués"),          # fraude confirmée : montant immobilisé, ni rendu ni envoyé
    ("pending", "En attente"),            # retrait en cours de paiement
]


def new_reference() -> str:
    return "DX" + secrets.token_hex(5).upper()


class Transaction(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="sent_transactions"
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="received_transactions"
    )
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    description = models.TextField(blank=True)
    is_anomaly = models.BooleanField(default=False)
    anomaly_score = models.FloatField(default=0.0)
    anomaly_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    reference = models.CharField(max_length=16, unique=True, null=True, blank=True)
    status = models.CharField(max_length=12, choices=TX_STATUS, default="completed", db_index=True)
    device_id = models.CharField(max_length=64, blank=True)
    channel = models.CharField(max_length=10, default="web")
    country = models.CharField(max_length=2, default="DJ")

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = new_reference()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.transaction_type} - {self.amount} Fdj ({self.created_at.strftime("%d/%m/%Y %H:%M")})'

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Transaction"
        indexes = [models.Index(fields=["sender", "created_at"]), models.Index(fields=["receiver", "created_at"])]


class DepositRequest(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="deposit_requests"
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    sender_number = models.CharField(max_length=20)
    screenshot = models.ImageField(upload_to="deposits/", blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Dépôt {self.user.djib_id} - {self.amount} Fdj ({self.status})"

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Demande de dépôt"


class WithdrawalRequest(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="withdrawal_requests"
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    receiver_number = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    admin_note = models.TextField(blank=True)
    transaction = models.OneToOneField(Transaction, null=True, blank=True, on_delete=models.SET_NULL,
                                       related_name="withdrawal_request")
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Retrait {self.user.djib_id} - {self.amount} Fdj ({self.status})"

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Demande de retrait"


class AnomalyAlert(models.Model):
    """Alerte IA = dossier d'enquête traité par un administrateur (humain dans la boucle)."""
    CASE_STATUS = [("open", "À traiter"), ("confirmed", "Fraude confirmée"), ("false_positive", "Faux positif"),
                   ("escalated", "Escaladé")]
    DECISIONS = [("review", "Revue"), ("hold", "Fonds réservés"), ("block", "Refusé")]
    PRIORITY = [(1, "Basse"), (2, "Moyenne"), (3, "Haute"), (4, "Critique")]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="anomaly_alerts"
    )
    transaction = models.ForeignKey(
        Transaction, on_delete=models.CASCADE, related_name="alerts", null=True, blank=True
    )
    reason = models.TextField()
    score = models.FloatField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    assessment = models.OneToOneField("fraud.RiskAssessment", null=True, blank=True, on_delete=models.SET_NULL,
                                      related_name="alert")
    decision = models.CharField(max_length=8, choices=DECISIONS, default="review")
    priority = models.PositiveSmallIntegerField(choices=PRIORITY, default=2)
    status = models.CharField(max_length=16, choices=CASE_STATUS, default="open", db_index=True)
    analyst = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="handled_alerts")
    notes = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        self.is_resolved = self.status != "open"   # compatibilité avec les écrans d'origine
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Alerte anomalie - {self.user.djib_id} ({self.created_at.strftime("%d/%m/%Y")})'

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Alerte anomalie"
