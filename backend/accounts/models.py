"""
Comptes clients + signaux de sécurité nécessaires à la détection de fraude.

Nouveautés par rapport à l'ancienne version :
  * `Device` et `LoginEvent` : journal des appareils et des connexions
    (réussies ET échouées) → détection de prise de contrôle de compte (ATO),
    de credential stuffing et de fermes d'appareils (identités synthétiques) ;
  * `password_changed_at`, `sim_swap_at` : signaux d'ATO / SIM-swap ;
  * `held_balance` : fonds gelés en attente de revue (décision HOLD).
"""
import secrets

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email requis")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_analyst", True)
        return self.create_user(email, password, **extra)


def new_djib_id() -> str:
    while True:
        candidate = f"Djib{secrets.randbelow(90000) + 10000}"
        if not User.objects.filter(djib_id=candidate).exists():
            return candidate


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=150)
    address = models.CharField(max_length=255, blank=True)
    djib_id = models.CharField(max_length=12, unique=True, blank=True, db_index=True)

    balance = models.DecimalField(max_digits=15, decimal_places=0, default=0)
    held_balance = models.DecimalField(max_digits=15, decimal_places=0, default=0)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_analyst = models.BooleanField(default=False, help_text="Accès au centre de risque")
    is_blocked = models.BooleanField(default=False)
    blocked_reason = models.TextField(blank=True)
    blocked_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    password_changed_at = models.DateTimeField(null=True, blank=True)
    sim_swap_at = models.DateTimeField(null=True, blank=True, help_text="Signal opérateur (SIM-swap)")
    created_at = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name", "phone"]
    objects = UserManager()

    class Meta:
        verbose_name = "Client"

    def save(self, *args, **kwargs):
        if not self.djib_id:
            self.djib_id = new_djib_id()
        super().save(*args, **kwargs)

    def set_password(self, raw):
        super().set_password(raw)
        if self.pk:
            self.password_changed_at = timezone.now()

    @property
    def first_name(self):
        return self.full_name.split(" ")[0] if self.full_name else ""

    @property
    def account_age_days(self) -> float:
        return (timezone.now() - self.created_at).total_seconds() / 86400

    def __str__(self):
        return f"{self.full_name} ({self.djib_id})"


class Device(models.Model):
    """Un appareil (navigateur ou téléphone) identifié par un identifiant opaque."""
    device_id = models.CharField(max_length=64, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    label = models.CharField(max_length=120, blank=True)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)
    trusted = models.BooleanField(default=False)

    class Meta:
        unique_together = ("device_id", "user")


class LoginEvent(models.Model):
    email = models.EmailField(db_index=True)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="logins")
    success = models.BooleanField()
    device_id = models.CharField(max_length=64, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    country = models.CharField(max_length=2, default="DJ")
    channel = models.CharField(max_length=10, default="web")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
