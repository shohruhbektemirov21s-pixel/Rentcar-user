"""Sharh biznes-mantiqi (M7.1).

Qoidalar:
- Sharh faqat `completed` booking uchun ochiladi.
- Faqat ishtirokchi (renter yoki car.owner) yoza oladi; `target` — ikkinchi
  ishtirokchi (avtomatik, mijozdan olinmaydi).
- Takror yozish → `already_reviewed` (409); poyga sharoitida unique constraint
  himoya qiladi.
"""
from django.db import IntegrityError, transaction

from apps.bookings.models import Booking, BookingStatus
from apps.common.exceptions import DomainError

from .models import Review


class ReviewError(DomainError):
    default_code = "review_error"
    default_detail = "Sharh qoldirib bo'lmadi."


@transaction.atomic
def create_review(*, booking: Booking, author, rating: int, text: str = "") -> Review:
    """Ishtirokchi ikkinchi tomonga sharh qoldiradi."""
    booking = Booking.objects.select_related("car").get(pk=booking.pk)

    participants = {booking.renter_id, booking.car.owner_id}
    if author.id not in participants:
        raise DomainError("Sharhni faqat ijara ishtirokchisi yozadi.", code="forbidden")
    if booking.status != BookingStatus.COMPLETED:
        raise ReviewError("Sharh faqat yakunlangan ijara uchun qoldiriladi.")

    # target — muallif bo'lmagan ikkinchi ishtirokchi.
    target_id = booking.car.owner_id if author.id == booking.renter_id else booking.renter_id

    if booking.reviews.filter(author=author).exists():
        raise ReviewError("Bu ijaraga allaqachon sharh qoldirgansiz.", code="already_reviewed")

    try:
        return Review.objects.create(
            booking=booking,
            author=author,
            target_id=target_id,
            rating=rating,
            text=(text or "").strip(),
        )
    except IntegrityError as exc:  # poyga sharoitida unique constraint himoyasi
        raise ReviewError(
            "Bu ijaraga allaqachon sharh qoldirgansiz.", code="already_reviewed"
        ) from exc


def car_reviews(car_id):
    """Mashina bookinglariga RENTERLAR yozgan sharhlar (mashina sifatini o'lchaydi).

    Owner→renter yo'nalishidagi sharhlar mashina sahifasiga chiqarilmaydi —
    ular renter reytingi uchun (kontrakt M7.1 agregat filtri bilan bir xil).
    """
    from django.db.models import F

    return (
        Review.objects.filter(booking__car_id=car_id, author_id=F("booking__renter_id"))
        .select_related("author")
        .order_by("-created_at")
    )
