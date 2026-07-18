"""Dispute (nizo) — ijarachi zalog ushlanishiga e'tiroz bildiradi (M5).

Oqim: booking `completed` + zalog `captured` bo'lganda ijarachi nizo ochadi →
admin hal qiladi (release / capture / reject). Qoidalar `services.py` da.
"""
from django.conf import settings
from django.db import models

from apps.common.models import BaseModel
from apps.common.validators import IMAGE_UPLOAD_VALIDATORS


class DisputeStatus(models.TextChoices):
    PENDING = "pending", "Ko'rib chiqilmoqda"
    RESOLVED_RELEASE = "resolved_release", "Zalog qaytarildi"
    RESOLVED_CAPTURE = "resolved_capture", "Ushlangani tasdiqlandi"
    REJECTED = "rejected", "Rad etildi"


class DisputeType(models.TextChoices):
    DEPOSIT = "deposit", "Zalog"
    DAMAGE = "damage", "Zarar"
    SERVICE = "service", "Xizmat"
    OTHER = "other", "Boshqa"


def dispute_image_path(instance: "Dispute", filename: str) -> str:
    return f"disputes/{instance.booking_id}/{filename}"


class Dispute(BaseModel):
    booking = models.ForeignKey(
        "bookings.Booking", on_delete=models.CASCADE, related_name="disputes"
    )
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="disputes_opened"
    )
    reason = models.TextField("Sabab")
    # M7.4 — nizo turi va ixtiyoriy dalil-rasm.
    type = models.CharField(
        "Turi", max_length=16, choices=DisputeType.choices, default=DisputeType.DEPOSIT
    )
    image = models.ImageField(
        "Dalil",
        null=True,
        blank=True,
        upload_to=dispute_image_path,
        validators=IMAGE_UPLOAD_VALIDATORS,
    )
    status = models.CharField(
        max_length=20,
        choices=DisputeStatus.choices,
        default=DisputeStatus.PENDING,
        db_index=True,
    )
    resolution = models.TextField("Admin izohi", blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="disputes_resolved",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Nizo (dispute)"
        verbose_name_plural = "Nizolar (dispute)"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["booking", "status"])]
        constraints = [
            # Bir bookingga bir vaqtda faqat bitta ochiq (pending) nizo.
            models.UniqueConstraint(
                fields=["booking"],
                condition=models.Q(status="pending"),
                name="one_pending_dispute_per_booking",
            ),
        ]

    def __str__(self) -> str:
        return f"Dispute(booking={self.booking_id}, {self.status})"
