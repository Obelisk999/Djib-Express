from django.contrib import admin

from .models import AgentRun, ThreatIntel


@admin.register(ThreatIntel)
class ThreatAdmin(admin.ModelAdmin):
    list_display = ("title", "source", "technique", "severity", "status", "created_at")
    list_filter = ("status", "severity", "category")


admin.site.register(AgentRun)
