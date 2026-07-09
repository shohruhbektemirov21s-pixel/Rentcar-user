"""Ijara (booking) va uning holat mashinasi.

Holatlar (README §5):
    pending → confirmed → active → returned → completed
                    └──────────────┴────────→ cancelled
O'tishlar faqat services.py orqali bajariladi (biznes qoidalari markazda).
"""
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.common.models import BaseModel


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
