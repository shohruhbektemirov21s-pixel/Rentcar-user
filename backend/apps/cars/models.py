"""Mashina va uning rasmlari.

Joylashuv `PointField(geography=True)` — masofa metrlarda aniq hisoblanadi
("yaqinimdagi mashinalar", ST_DWithin). Zalog summasi owner tomonidan
qo'lda kiritilishi mumkin; kiritilmasa kunlik narxdan avtomatik hisoblanadi.
"""
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.core.validators import MinValueValidator
from django.db import models

from apps.common.models import BaseModel
from apps.common.validators import IMAGE_UPLOAD_VALIDATORS


class CarStatus(models.TextChoices):
    AVAILABLE = "available", "Bo'sh"
    RENTED = "rented", "Ijarada"
    MAINTENANCE = "maintenance", "Ta'mirda"
    HIDDEN = "hidden", "Yashirilgan"


class FuelPolicy(models.TextChoices):
    FULL_TO_FULL = "full_to_full", "To'la olib, to'la qaytarish"
    SAME_LEVEL = "same_level", "Olingandagi darajada qaytarish"


class Car(BaseModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cars"
    )
    brand = models.CharField("Marka", max_length=50)
    model = models.CharField("Model", max_length=50)
    year = models.PositiveSmallIntegerField("Yil")
    plate_number = models.CharField("Davlat raqami", max_length=15, unique=True)

    price_per_day = models.DecimalField(
        "Kunlik narx",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
    )
    # None bo'lsa — avtomatik (narx * DEPOSIT_DEFAULT_RATE).
    deposit_amount = models.DecimalField(
        "Zalog (qo'lda)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )

    # M7.5 — ijara shartlari: null = kunlik km cheklovi yo'q.
    km_limit_per_day = models.PositiveIntegerField(
        "Kunlik km cheklovi", null=True, blank=True
    )
    fuel_policy = models.CharField(
        "Yoqilg'i siyosati",
        max_length=16,
        choices=FuelPolicy.choices,
        default=FuelPolicy.FULL_TO_FULL,
    )
    tech_passport_no = models.CharField("Texpasport raqami", max_length=20, blank=True)

    location = gis_models.PointField("Joylashuv", geography=True, srid=4326)
    address = models.CharField("Manzil", max_length=255, blank=True)
    description = models.TextField("Tavsif", blank=True)
    status = models.CharField(
        max_length=16, choices=CarStatus.choices, default=CarStatus.AVAILABLE, db_index=True
    )

    class Meta:
        verbose_name = "Mashina"
        verbose_name_plural = "Mashinalar"
        indexes = [
            models.Index(fields=["status", "price_per_day"]),
            models.Index(fields=["owner", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.brand} {self.model} ({self.plate_number})"

    @property
    def effective_deposit(self) -> Decimal:
        """Amaldagi zalog: qo'lda kiritilgan bo'lsa o'sha, aks holda avtomatik."""
        if self.deposit_amount is not None:
            return self.deposit_amount
        auto = self.price_per_day * settings.DEPOSIT_DEFAULT_RATE
        return auto.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def car_photo_path(instance: "CarPhoto", filename: str) -> str:
    return f"cars/{instance.car_id}/{filename}"


class CarPhoto(BaseModel):
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to=car_photo_path, validators=IMAGE_UPLOAD_VALIDATORS)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "Mashina rasmi"
        verbose_name_plural = "Mashina rasmlari"
        ordering = ("order", "created_at")

    def __str__(self) -> str:
        return f"Photo({self.car_id}, #{self.order})"


class CarBlockedDate(BaseModel):
    """Owner mashinani vaqtincha band qilib qo'yadigan oraliq (M7.5).

    Shu oraliq bilan kesishgan sanalar uchun booking yaratib/tasdiqlab
    bo'lmaydi (bookings.services overlap tekshiruvida hisobga olinadi).
    """

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="blocked_dates")
    start_date = models.DateField("Boshlanish")
    end_date = models.DateField("Tugash")
    reason = models.CharField("Sabab", max_length=255, blank=True)

    class Meta:
        verbose_name = "Band sana oralig'i"
        verbose_name_plural = "Band sana oraliqlari"
        ordering = ("start_date",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")),
                name="blocked_date_end_after_start",
            ),
        ]
        indexes = [models.Index(fields=["car", "start_date", "end_date"])]

    def __str__(self) -> str:
        return f"BlockedDate({self.car_id}, {self.start_date}..{self.end_date})"
