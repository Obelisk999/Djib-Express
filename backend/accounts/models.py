import random
import string
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email requis')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_admin', True)
        return self.create_user(email, password, **extra_fields)


def generate_djib_id():
    digits = ''.join(random.choices(string.digits, k=5))
    candidate = f'Djib{digits}'
    while User.objects.filter(djib_id=candidate).exists():
        digits = ''.join(random.choices(string.digits, k=5))
        candidate = f'Djib{digits}'
    return candidate


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, unique=True)
    address = models.TextField()
    full_name = models.CharField(max_length=150)
    djib_id = models.CharField(max_length=20, unique=True, blank=True)
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)
    blocked_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name', 'phone']

    objects = UserManager()

    def save(self, *args, **kwargs):
        if not self.djib_id:
            self.djib_id = generate_djib_id()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.full_name} ({self.djib_id})'

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
