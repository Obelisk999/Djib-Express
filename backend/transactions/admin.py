from django.contrib import admin
from .models import Transaction, DepositRequest, WithdrawalRequest, AnomalyAlert


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_type', 'sender', 'receiver', 'amount', 'is_anomaly', 'anomaly_score', 'created_at')
    list_filter = ('transaction_type', 'is_anomaly')
    search_fields = ('sender__djib_id', 'receiver__djib_id')


@admin.register(DepositRequest)
class DepositAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'platform', 'status', 'created_at')
    list_filter = ('status', 'platform')


@admin.register(WithdrawalRequest)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'platform', 'receiver_number', 'status', 'created_at')
    list_filter = ('status', 'platform')


@admin.register(AnomalyAlert)
class AnomalyAlertAdmin(admin.ModelAdmin):
    list_display = ('user', 'score', 'is_resolved', 'created_at')
    list_filter = ('is_resolved',)
