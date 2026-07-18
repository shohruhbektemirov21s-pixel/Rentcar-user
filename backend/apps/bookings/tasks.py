"""Ijara fon vazifalari (Celery beat) — M7.6.

`auto_cancel_stale_bookings` — owner `BOOKING_AUTO_CANCEL_HOURS` (default 24)
ichida tasdiqlamagan PENDING ijaralarni avtomatik bekor qiladi. Bu tizim-yo'li:
`cancel_booking` servisidan ATAYLAB foydalanmaydi (u amaldagi user talab
qiladi); shunchaki status-guard bilan atomar yangilanadi, so'ng renter'ga push.

PENDING'da zalog hali bloklanmagan (hold faqat confirm'da) — lekin confirm
fazalari orasidagi crash'da HELD qolishi mumkin. Bunday holatda bekordan so'ng
zalog lock TASHQARISIDA ozod qilinadi (A1); release yiqilsa — reconcile'dagi
bekor-booking backstop'i keyingi siklda qayta uradi.
"""
import logging
from datetime import timedelta
from decimal import Decimal

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.payments.models import DepositStatus
from apps.payments.providers import PaymentError
from apps.payments.services import settle_deposit

from .models import Booking, BookingStatus
from .services import _notify_booking

logger = logging.getLogger("apps.bookings.tasks")


@shared_task
def auto_cancel_stale_bookings() -> dict:
    """Eskirgan PENDING ijaralarni bekor qiladi. Har soatda (Celery beat)."""
    hours = getattr(settings, "BOOKING_AUTO_CANCEL_HOURS", 24)
    cutoff = timezone.now() - timedelta(hours=hours)

    stale_ids = list(
        Booking.objects.filter(
            status=BookingStatus.PENDING, created_at__lt=cutoff
        ).values_list("id", flat=True)[:500]
    )

    cancelled = 0
    for booking_id in stale_ids:
        with transaction.atomic():
            booking = (
                Booking.objects.select_for_update(of=("self",))
                .select_related("payment")
                .get(pk=booking_id)
            )
            if booking.status != BookingStatus.PENDING:  # poyga guardi
                continue
            # Confirm fazalari orasidagi crash'da PENDING'da HELD qolgan bo'lishi
            # mumkin — bekordan keyin (lock tashqarisida) ozod qilamiz.
            needs_release = booking.payment.deposit_status == DepositStatus.HELD
            payment = booking.payment
            booking.status = BookingStatus.CANCELLED
            booking.save(update_fields=["status", "updated_at"])
            # Push commit'dan keyin ketadi (notify_user → transaction.on_commit).
            _notify_booking(
                booking.renter_id,
                "Ijara bekor qilindi",
                "Egasi 24 soat ichida tasdiqlamadi — ijara avtomatik bekor qilindi.",
                booking,
            )
        cancelled += 1

        if needs_release:
            # Lock ushlanmaydi (A1); idempotent. Yiqilsa — reconcile backstop'i
            # (bekor bookingdagi HELD) keyingi siklda qayta uradi.
            try:
                settle_deposit(payment, deduction=Decimal("0"))
            except PaymentError:
                logger.warning(
                    "auto-cancel: booking %s zalogi ozod bo'lmadi, reconcile qayta uradi",
                    booking_id,
                )

    if cancelled:
        logger.info("auto-cancel: %s ta eskirgan PENDING ijara bekor qilindi", cancelled)
    return {"cancelled": cancelled}
