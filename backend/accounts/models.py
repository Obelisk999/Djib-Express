"""
Comptes Djib Express.

Le modèle `User` d'origine est conservé (e-mail, téléphone, adresse, ID Djib,
solde, rôles is_admin / is_staff, blocage). Ajouts pour la détection de fraude :
  * held_balance        : fonds réservés pendant qu'un analyste vérifie un transfert ;
  * password_changed_at : un mot de passe changé juste avant un gros transfert
                          est un signal de prise de contrôle de compte ;
  * sim_swap_at         : signal opérateur « carte SIM changée » ;
  * blocked_by          : qui a bloqué le compte (traçabilité) ;
  * Device, LoginEvent  : appareils connus et journal des connexions (réussies
                          ET échouées), pour les règles de prise de contrôle.
"""
import secrets

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email requis")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_admin", True)
        return self.create_user(email, password, **extra_fields)


def generate_djib_id():
    """Identifiant public « Djib » + 5 chiffres, tiré avec un générateur cryptographique."""
    while True:
        candidate = f"Djib{secrets.randbelow(90000) + 10000}"
        if not User.objects.filter(djib_id=candidate).exists():
            return candidate


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, unique=True)
    address = models.TextField()
    full_name = models.CharField(max_length=150)
    djib_id = models.CharField(max_length=20, unique=True, blank=True)
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    held_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00,
                                       help_text="Fonds réservés en attente de vérification")

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False, help_text="Accès au Centre de Contrôle")
    is_blocked = models.BooleanField(default=False)
    blocked_reason = models.TextField(blank=True)
    blocked_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # Gel (sécurité maximale) : fraude confirmée. Tout le solde est immobilisé, le compte
    # ne peut plus ni envoyer, ni recevoir, ni retirer, ni être crédité d'un dépôt.
    is_frozen = models.BooleanField(default=False, help_text="Compte gelé après fraude confirmée")
    frozen_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00,
                                         help_text="Solde immobilisé au moment du gel")
    frozen_at = models.DateTimeField(null=True, blank=True)

    password_changed_at = models.DateTimeField(null=True, blank=True)
    sim_swap_at = models.DateTimeField(null=True, blank=True, help_text="Signal opérateur (SIM-swap)")

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    # Présence en temps réel (Centre de contrôle > Temps réel) : mis à jour par le middleware
    last_seen = models.DateTimeField(null=True, blank=True, db_index=True)
    last_channel = models.CharField(max_length=10, blank=True)
    last_path = models.CharField(max_length=120, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name", "phone"]

    objects = UserManager()

    def save(self, *args, **kwargs):
        if not self.djib_id:
            self.djib_id = generate_djib_id()
        super().save(*args, **kwargs)

    def set_password(self, raw_password):
        super().set_password(raw_password)
        if self.pk:  # pas à la création du compte
            self.password_changed_at = timezone.now()

    @property
    def is_controller(self) -> bool:
        """Accès au Centre de Contrôle (administrateurs et équipe risque)."""
        return self.is_admin or self.is_staff

    @property
    def account_age_days(self) -> float:
        return (timezone.now() - self.created_at).total_seconds() / 86400

    def __str__(self):
        return f"{self.full_name} ({self.djib_id})"

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"


class Device(models.Model):
    """Un appareil (navigateur ou téléphone) identifié par un identifiant opaque."""
    device_id = models.CharField(max_length=64, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    label = models.CharField(max_length=120, blank=True)
    first_seen = models.DateTimeField(default=timezone.now)
    last_seen = models.DateTimeField(auto_now=True)
    trusted = models.BooleanField(default=False)

    class Meta:
        unique_together = ("device_id", "user")
        verbose_name = "Appareil"


class LoginEvent(models.Model):
    email = models.EmailField(db_index=True)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="logins")
    success = models.BooleanField()
    device_id = models.CharField(max_length=64, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    country = models.CharField(max_length=2, default="DJ")
    channel = models.CharField(max_length=10, default="web")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Connexion"
