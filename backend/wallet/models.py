from django.conf import settings
from django.db import models
from django.utils import timezone

PLATFORMS = [("waafi", "Waafi"), ("saba", "Saba"), ("cac", "CAC Pay"), ("dmoney", "D-Money")]


class Transaction(models.Model):
    """
    Une opération du portefeuille. Le statut reflète la DÉCISION du moteur de
    risque, prise AVANT tout mouvement d'argent (pré-autorisation).
    """
    TYPES = [("transfer", "Transfert"), ("deposit", "Dépôt"), ("withdrawal", "Retrait")]
    STATUS = [
        ("completed", "Effectué"),
        ("held", "En vérification"),        # HOLD : fonds gelés, revue analyste
        ("rejected", "Refusé"),             # BLOCK
        ("reversed", "Annulé et remboursé"),  # fraude confirmée après HOLD
        ("pending", "En attente"),
    ]
    reference = models.CharField(max_length=16, unique=True)
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="sent")
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="received")
    tx_type = models.CharField(max_length=12, choices=TYPES)
    amount = models.DecimalField(max_digits=15, decimal_places=0)
    description = models.CharField(max_length=140, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="completed", db_index=True)
    device_id = models.CharField(max_length=64, blank=True)
    channel = models.CharField(max_length=10, default="web")
    country = models.CharField(max_length=2, default="DJ")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["sender", "created_at"]), models.Index(fields=["receiver", "created_at"])]

    def __str__(self):
        return f"{self.reference} {self.get_tx_type_display()} {self.amount} Fdj"


class DepositRequest(models.Model):
    STATUS = [("pending", "En attente"), ("approved", "Validé"), ("rejected", "Refusé")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="deposits")
    amount = models.DecimalField(max_digits=15, decimal_places=0)
    platform = models.CharField(max_length=10, choices=PLATFORMS)
    sender_number = models.CharField(max_length=20)
    proof = models.ImageField(upload_to="deposits/", blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    admin_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class WithdrawalRequest(models.Model):
    STATUS = [("pending", "En attente"), ("approved", "Payé"), ("rejected", "Refusé")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="withdrawals")
    amount = models.DecimalField(max_digits=15, decimal_places=0)
    platform = models.CharField(max_length=10, choices=PLATFORMS)
    receiver_number = models.CharField(max_length=20)
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    admin_note = models.CharField(max_length=255, blank=True)
    transaction = models.OneToOneField(Transaction, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
