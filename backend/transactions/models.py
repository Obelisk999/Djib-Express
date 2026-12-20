from django.db import models
from django.conf import settings


PLATFORM_CHOICES = [
    ('waafi', 'Waafi'),
    ('saba', 'Saba'),
    ('cac', 'CAC'),
    ('dmoney', 'D-Money'),
]

STATUS_CHOICES = [
    ('pending', 'En attente'),
    ('approved', 'Approuvé'),
    ('rejected', 'Refusé'),
]

TRANSACTION_TYPES = [
    ('transfer', 'Transfert'),
    ('deposit', 'Dépôt'),
    ('withdrawal', 'Retrait'),
]


class Transaction(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='sent_transactions'
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='received_transactions'
    )
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    description = models.TextField(blank=True)
    is_anomaly = models.BooleanField(default=False)
    anomaly_score = models.FloatField(default=0.0)
    anomaly_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.transaction_type} - {self.amount} Fdj ({self.created_at.strftime("%d/%m/%Y %H:%M")})'

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Transaction'


class DepositRequest(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='deposit_requests'
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    sender_number = models.CharField(max_length=20)
    screenshot = models.ImageField(upload_to='deposits/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Dépôt {self.user.djib_id} - {self.amount} Fdj ({self.status})'

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Demande de dépôt'


class WithdrawalRequest(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='withdrawal_requests'
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    receiver_number = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Retrait {self.user.djib_id} - {self.amount} Fdj ({self.status})'

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Demande de retrait'


class AnomalyAlert(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='anomaly_alerts'
    )
    transaction = models.ForeignKey(
        Transaction, on_delete=models.CASCADE, related_name='alerts'
    )
    reason = models.TextField()
    score = models.FloatField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Alerte anomalie - {self.user.djib_id} ({self.created_at.strftime("%d/%m/%Y")})'

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Alerte anomalie'
