"""KYC profili — MyID orqali tasdiqlangan pasport va prava ma'lumotlari.

Maxfiylik: pasport/prava raqamlari shaxsiy ma'lumot. Prod'da bu maydonlar
shifrlangan holda saqlanishi kerak (README §8). Hozircha raqamlar bevosita
MyID'dan keladi va faqat tekshiruv holati (`license_verified`) biznesда
ishlatiladi.
"""
from django.conf import settings
from django.db import models

from apps.common.models import BaseModel


class MyIdStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    PROCESSING = "processing", "Tekshirilmoqda"
    VERIFIED = "verified", "Tasdiqlandi"
    REJECTED = "rejected", "Rad etildi"


class KycProfile(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="kyc"
    )
    passport_no = models.CharField("Pasport", max_length=20, blank=True)
    license_no = models.CharField("Prava", max_length=20, blank=True)
    license_verified = models.BooleanField("Prava tasdiqlangan", default=False)
    myid_status = models.CharField(
        max_length=16, choices=MyIdStatus.choices, default=MyIdStatus.PENDING
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "KYC profil"
        verbose_name_plural = "KYC profillar"

    def __str__(self) -> str:
        return f"KYC({self.user_id}, {self.myid_status})"
