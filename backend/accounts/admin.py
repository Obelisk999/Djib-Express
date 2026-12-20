from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Device, LoginEvent, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("djib_id", "full_name", "email", "phone", "balance", "held_balance", "is_blocked", "is_admin",
                    "created_at")
    list_filter = ("is_blocked", "is_admin", "is_staff")
    search_fields = ("djib_id", "email", "full_name", "phone")
    ordering = ("-created_at",)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Informations personnelles", {"fields": ("full_name", "phone", "address", "djib_id", "balance",
                                                  "held_balance")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_admin", "is_superuser", "is_blocked",
                                    "blocked_reason")}),
        ("Signaux de sécurité", {"fields": ("password_changed_at", "sim_swap_at")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",),
                             "fields": ("email", "full_name", "phone", "address", "password1", "password2")}),)


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("device_id", "user", "trusted", "first_seen", "last_seen")
    search_fields = ("device_id", "user__djib_id")


@admin.register(LoginEvent)
class LoginEventAdmin(admin.ModelAdmin):
    list_display = ("email", "success", "channel", "country", "ip", "created_at")
    list_filter = ("success", "channel")
