from django.contrib import admin

from .models import FraudCase, RiskAssessment, RuleSetVersion, Watchlist


@admin.register(RiskAssessment)
class RiskAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "tx_type", "amount", "score", "decision", "rules_version", "model_version")
    list_filter = ("decision", "is_preview", "serving_mode")


admin.site.register(FraudCase)
admin.site.register(Watchlist)
admin.site.register(RuleSetVersion)
