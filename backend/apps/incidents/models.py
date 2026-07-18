"""Zarar yoki jarima — zalogdan ushlab qolish uchun asos (README §6.1)."""
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.common.models import BaseModel
from apps.common.validators import IMAGE_UPLOAD_VALIDATORS


class IncidentType(models.TextChoices):
    DAMAGE = "damage", "Zarar"
    FINE = "fine", "Jarima"


class Incident(BaseModel):
    booking = models.ForeignKey(
        "bookings.Booking", on_delete=models.CASCADE, related_name="incidents"
    )
    type = models.CharField(max_length=16, choices=IncidentType.choices)
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )

    class Meta:
        verbose_name = "Nizo"
        verbose_name_plural = "Nizolar"
        ordering = ("created_at",)

    def __str__(self) -> str:
        return f"{self.get_type_display()} — {self.amount}"


def incident_photo_path(instance: "IncidentPhoto", filename: str) -> str:
    return f"incidents/{instance.incident_id}/{filename}"


class IncidentPhoto(BaseModel):
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to=incident_photo_path, validators=IMAGE_UPLOAD_VALIDATORS)

    class Meta:
        verbose_name = "Nizo dalili"
