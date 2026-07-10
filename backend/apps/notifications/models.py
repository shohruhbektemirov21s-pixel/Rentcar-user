"""Bildirishnoma modellari — push token ro'yxati.

Bitta foydalanuvchida bir nechta qurilma (token) bo'lishi mumkin. Token
unique: bir xil qurilma ikki hisobga ulanib, keyin qayta ro'yxatdan o'tsa —
`register_token` egani yangilaydi (token ko'chib o'tadi), takror yozuv yaratmaydi.
"""
from django.conf import settings
from django.db import models

from apps.common.models import BaseModel


class Platform(models.TextChoices):
    IOS = "ios", "iOS"
    ANDROID = "android", "Android"
    WEB = "web", "Web"


class PushToken(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="push_tokens",
        verbose_name="Foydalanuvchi",
    )
    # Expo push token (`ExponentPushToken[...]`) — qurilmaga xos, unique.
    token = models.CharField("Push token", max_length=255, unique=True)
    platform = models.CharField(
        "Platforma", max_length=10, choices=Platform.choices, default=Platform.ANDROID
    )
    # Expo `DeviceNotRegistered` qaytarsa token o'chirilmaydi, faqat o'chiriladi
    # (is_active=False) — tarix va qayta faollashtirish uchun.
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        verbose_name = "Push token"
        verbose_name_plural = "Push tokenlar"
        indexes = [models.Index(fields=["user", "is_active"])]

    def __str__(self) -> str:
        return f"PushToken(user={self.user_id}, {self.platform}, active={self.is_active})"
