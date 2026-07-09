"""Foydalanuvchi modeli — telefon raqami asosidagi autentifikatsiya.

Login parol emas, balki telefon + SMS OTP (M1) orqali. Shuning uchun
`USERNAME_FIELD = "phone"` va parol odatda ishlatilmaydi (unusable).
"""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models

from apps.common.models import TimeStampedModel

# O'zbekiston E.164 formati: +998 dan keyin 9 raqam.
uz_phone_validator = RegexValidator(
    regex=r"^\+998\d{9}$",
    message="Telefon +998XXXXXXXXX formatida bo'lishi kerak.",
)


class Role(models.TextChoices):
    RENTER = "renter", "Ijarachi"
    OWNER = "owner", "Egasi / Operator"
    ADMIN = "admin", "Administrator"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, phone: str, password: str | None, **extra):
        if not phone:
            raise ValueError("Telefon raqami majburiy.")
        user = self.model(phone=phone, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, phone: str, password: str | None = None, **extra):
        extra.setdefault("role", Role.RENTER)
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(phone, password, **extra)

    def create_superuser(self, phone: str, password: str, **extra):
        extra.update(role=Role.ADMIN, is_staff=True, is_superuser=True, is_verified=True)
        return self._create(phone, password, **extra)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    phone = models.CharField(
        "Telefon", max_length=13, unique=True, validators=[uz_phone_validator]
    )
    full_name = models.CharField("F.I.O.", max_length=150, blank=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.RENTER)

    # KYC (MyID) yakunlanganda True bo'ladi — ijara olish sharti (M1).
    is_verified = models.BooleanField("Tasdiqlangan", default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"
        indexes = [models.Index(fields=["role"])]

    def __str__(self) -> str:
        return f"{self.full_name or 'User'} ({self.phone})"

    @property
    def is_renter(self) -> bool:
        return self.role == Role.RENTER

    @property
    def is_owner(self) -> bool:
        return self.role == Role.OWNER

    @property
    def can_rent(self) -> bool:
        """Ijara olish uchun KYC (pasport + prava) tasdiqlangan bo'lishi shart."""
        return self.is_active and self.is_verified


class OtpCode(TimeStampedModel):
    """SMS orqali yuborilgan bir martalik kod.

    Kodning o'zi saqlanmaydi — faqat HMAC-SHA256 hashi (agar baza sizib chiqsa
    ham kod tiklanmaydi). Har telefon uchun bir vaqtda faqat bitta faol kod.
    """

    MAX_ATTEMPTS = 5

    phone = models.CharField(max_length=13, db_index=True)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)

    class Meta:
        verbose_name = "SMS kod"
        verbose_name_plural = "SMS kodlar"
        indexes = [models.Index(fields=["phone", "is_used"])]

    def __str__(self) -> str:
        return f"OTP({self.phone}, used={self.is_used})"
