from django.contrib import admin

from .models import AnomalyAlert, DepositRequest, Transaction, WithdrawalRequest


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "transaction_type", "sender", "receiver", "amount", "status", "is_anomaly",
                    "anomaly_score", "created_at")
    list_filter = ("transaction_type", "status", "is_anomaly", "channel")
    search_fields = ("reference", "sender__djib_id", "receiver__djib_id")


@admin.register(DepositRequest)
class DepositAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "platform", "status", "created_at")
    list_filter = ("status", "platform")


@admin.register(WithdrawalRequest)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "platform", "receiver_number", "status", "created_at")
    list_filter = ("status", "platform")


@admin.register(AnomalyAlert)
class AnomalyAlertAdmin(admin.ModelAdmin):
    list_display = ("user", "decision", "score", "status", "priority", "analyst", "created_at")
    list_filter = ("status", "decision", "priority")
