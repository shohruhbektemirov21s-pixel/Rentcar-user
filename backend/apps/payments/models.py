"""To'lov va zalog holati.

Zalog (deposit) hayotiy davri README §6.1 ning yuragi:
    HELD → (CAPTURED | RELEASED)
Har bir provayder chaqiruvi PaymentEvent sifatida audit'ga yoziladi.
"""
from django.conf import settings
from django.db import models

from apps.common.models import BaseModel


class Provider(models.TextChoices):
    PAYME = "payme", "Payme"
    CLICK = "click", "Click"
    UZUM = "uzum", "Uzum"
    FAKE = "fake", "Fake (dev)"


class DepositStatus(models.TextChoices):
    NONE = "none", "Yo'q"
    HELD = "held", "Bloklangan"
    CAPTURED = "captured", "Ushlab qolingan"
    RELEASED = "released", "Qaytarilgan"


class RentStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    PAID = "paid", "To'langan"
    FAILED = "failed", "Xato"


class Payment(BaseModel):
    booking = models.OneToOneField(
        "bookings.Booking", on_delete=models.CASCADE, related_name="payment"
    )
    provider = models.CharField(max_length=16, choices=Provider.choices, default=Provider.FAKE)

    rent_amount = models.DecimalField(max_digits=10, decimal_places=2)
    deposit_amount = models.DecimalField(max_digits=10, decimal_places=2)
    deposit_captured = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    deposit_status = models.CharField(
        max_length=16, choices=DepositStatus.choices, default=DepositStatus.NONE
    )
    rent_status = models.CharField(
        max_length=16, choices=RentStatus.choices, default=RentStatus.PENDING
    )

    hold_txn_id = models.CharField(max_length=128, blank=True)
    capture_txn_id = models.CharField(max_length=128, blank=True)

    class Meta:
        verbose_name = "To'lov"
        verbose_name_plural = "To'lovlar"

    def __str__(self) -> str:
        return f"Payment(booking={self.booking_id}, deposit={self.deposit_status})"


class EventStatus(models.TextChoices):
    """Saga (outbox) holati — provayder chaqiruvi va DB yozuvi orasidagi bosqich.

    PENDING yozuv provayder chaqiruvidan OLDIN yoziladi (intent qayd etiladi);
    chaqiruv + DB yozuvi muvaffaqiyatli bo'lsa CONFIRMED, provayder xato bersa
    FAILED bo'ladi. PENDING'da "muzlab" qolgan yozuvlar reconciliation task
    (A2) tomonidan qayta hal qilinadi — shu bilan "pul bloklangan, DB'da yo'q"
    (orphaned hold) holati topiladi va tuzatiladi.
    """

    PENDING = "pending", "Kutilmoqda"
    CONFIRMED = "confirmed", "Tasdiqlangan"
    FAILED = "failed", "Xato"


class PayoutStatus(models.TextChoices):
    PENDING = "pending", "Kutilmoqda"
    PAID = "paid", "To'langan"


class Payout(BaseModel):
    """Owner'ga to'lanadigan summa — ICHKI hisob-kitob yozuvi (M7.3).

    Ijara COMPLETED bo'lganda avtomatik yaratiladi (OneToOne — idempotent).
    Haqiqiy bank o'tkazmasi shartnomadan keyin; provider chaqiruvi ATAYLAB yo'q,
    admin qo'lda `mark-paid` qiladi.
    """

    booking = models.OneToOneField(
        "bookings.Booking", on_delete=models.CASCADE, related_name="payout"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payouts"
    )

    gross_amount = models.DecimalField(max_digits=10, decimal_places=2)
    commission_amount = models.DecimalField(max_digits=10, decimal_places=2)
    net_amount = models.DecimalField(max_digits=10, decimal_places=2)

    status = models.CharField(
        max_length=16, choices=PayoutStatus.choices, default=PayoutStatus.PENDING, db_index=True
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payouts_marked",
    )

    class Meta:
        verbose_name = "Payout"
        verbose_name_plural = "Payoutlar"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["owner", "status"])]

    def __str__(self) -> str:
        return f"Payout(booking={self.booking_id}, {self.net_amount}, {self.status})"


class PaymentEvent(BaseModel):
    """Audit + outbox yozuvi — har bir zalog/to'lov amali (README §8, A2).

    `idempotency_key` provayder chaqiruvining amal+booking bo'yicha yagona
    kaliti (`hold:{booking_id}`, `capture:{booking_id}`, ...). Bir kalit bir
    marta amalga oshadi — takror chaqiruv provayder tomonda ham, bu yerda ham
    (unique) bloklanadi.
    """

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="events")
    kind = models.CharField(max_length=32)  # authorize | capture | release | refund | charge_rent
    status = models.CharField(
        max_length=16, choices=EventStatus.choices, default=EventStatus.CONFIRMED
    )
    idempotency_key = models.CharField(max_length=128, null=True, blank=True, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    transaction_id = models.CharField(max_length=128, blank=True)
    raw = models.JSONField(default=dict)

    class Meta:
        verbose_name = "To'lov hodisasi"
        ordering = ("created_at",)
        indexes = [models.Index(fields=["status", "created_at"])]
