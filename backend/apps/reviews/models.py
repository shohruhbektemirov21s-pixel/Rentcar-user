"""Sharh (review) — ikki tomonlama reyting (M7.1).

Ijara yakunlangach (`completed`) har ikki ishtirokchi (renter va car.owner)
bir-biriga 1–5 baho + matn qoldiradi. `target` mijoz tomonidan kiritilmaydi —
services qatlamida ikkinchi ishtirokchi sifatida avtomatik aniqlanadi.
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.common.models import BaseModel


class Review(BaseModel):
    booking = models.ForeignKey(
        "bookings.Booking", on_delete=models.CASCADE, related_name="reviews"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_written"
    )
    target = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews_received"
    )
    rating = models.PositiveSmallIntegerField(
        "Baho", validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    text = models.TextField("Matn", blank=True)

    class Meta:
        verbose_name = "Sharh"
        verbose_name_plural = "Sharhlar"
        ordering = ("-created_at",)
        constraints = [
            # Bir booking'ga bir muallifdan faqat bitta sharh.
            models.UniqueConstraint(fields=["booking", "author"], name="one_review_per_author"),
        ]
        indexes = [models.Index(fields=["target", "created_at"])]

    def __str__(self) -> str:
        return f"Review(booking={self.booking_id}, {self.rating}/5)"
