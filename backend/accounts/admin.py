from django.contrib import admin

from .models import Device, LoginEvent, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("djib_id", "full_name", "email", "balance", "held_balance", "is_blocked", "is_analyst")
    search_fields = ("djib_id", "full_name", "email", "phone")
    list_filter = ("is_blocked", "is_analyst")


admin.site.register(Device)
admin.site.register(LoginEvent)
