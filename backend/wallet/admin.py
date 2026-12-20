from django.contrib import admin

from .models import DepositRequest, Transaction, WithdrawalRequest


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "tx_type", "sender", "receiver", "amount", "status", "created_at")
    list_filter = ("tx_type", "status")
    search_fields = ("reference",)


admin.site.register(DepositRequest)
admin.site.register(WithdrawalRequest)
