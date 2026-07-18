"""Ijara (booking) va uning holat mashinasi.

Holatlar (README §5):
    pending → confirmed → active → returned → completed
                    └──────────────┴────────→ cancelled
O'tishlar faqat services.py orqali bajariladi (biznes qoidalari markazda).
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.common.models import BaseModel
from apps.common.validators import IMAGE_UPLOAD_VALIDATORS


class BookingStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    CONFIRMED = "confirmed", "Tasdiqlangan"
    ACTIVE = "active", "Faol"
    RETURNED = "returned", "Qaytarilgan"
    COMPLETED = "completed", "Yakunlangan"
    CANCELLED = "cancelled", "Bekor qilingan"


class Booking(BaseModel):
    renter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings"
    )
    car = models.ForeignKey("cars.Car", on_delete=models.PROTECT, related_name="bookings")

    start_date = models.DateField()
    end_date = models.DateField()

    # Yaratilganda "muzlatilgan" qiymatlar — keyin mashina narxi o'zgarsa ham o'zgarmaydi.
    total_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )
    deposit_amount = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )

    status = models.CharField(
        max_length=16, choices=BookingStatus.choices, default=BookingStatus.PENDING, db_index=True
    )

    class Meta:
        verbose_name = "Ijara"
        verbose_name_plural = "Ijaralar"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")),
                name="booking_end_after_start",
            ),
        ]
        indexes = [models.Index(fields=["car", "status"])]

    def __str__(self) -> str:
        return f"Booking({self.car_id}, {self.status})"

    @property
    def days(self) -> int:
        return (self.end_date - self.start_date).days + 1  # ikkala kun ham hisobga olinadi


class InspectionPhase(models.TextChoices):
    PRE = "pre", "Topshirishdan oldin"
    POST = "post", "Qaytarish paytida"


def inspection_photo_path(instance: "InspectionPhoto", filename: str) -> str:
    return f"inspections/{instance.booking_id}/{filename}"


class InspectionPhoto(BaseModel):
    """Mashina topshirish/qaytarish dalil-rasmlari (M7.2).

    Slotlar: 1=old, 2=orqa, 3=chap, 4=o'ng, 5=salon, 6=odometr. Bir (booking,
    phase, slot) uchun bitta rasm — qayta yuklansa almashtiriladi (services).
    """

    booking = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name="inspection_photos"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="inspection_photos"
    )
    phase = models.CharField(max_length=4, choices=InspectionPhase.choices)
    slot = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(6)]
    )
    image = models.ImageField(upload_to=inspection_photo_path, validators=IMAGE_UPLOAD_VALIDATORS)
    odometer_km = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        verbose_name = "Texnik ko'rik rasmi"
        verbose_name_plural = "Texnik ko'rik rasmlari"
        ordering = ("phase", "slot")
        constraints = [
            models.UniqueConstraint(
                fields=["booking", "phase", "slot"], name="one_photo_per_slot"
            ),
        ]

    def __str__(self) -> str:
        return f"InspectionPhoto({self.booking_id}, {self.phase}#{self.slot})"
