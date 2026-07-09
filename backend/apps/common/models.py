"""Barcha app'lar meros oladigan abstrakt asosiy modellar."""
import uuid

from django.db import models


class TimeStampedModel(models.Model):
    """`created_at` / `updated_at` maydonlarini beruvchi abstrakt model."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UUIDModel(models.Model):
    """Birlamchi kalit sifatida UUID (tashqi ID'lar sanaladigan bo'lmasligi uchun).

    To'lov/booking kabi resurslarda ketma-ket integer ID xavfsizlik (IDOR,
    enumeratsiya) muammosi tug'diradi — shuning uchun UUIDv4 ishlatamiz.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimeStampedModel):
    """UUID PK + timestamp'lar — domen modellari uchun standart asos."""

    class Meta:
        abstract = True
