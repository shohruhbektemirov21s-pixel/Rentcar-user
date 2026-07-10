"""Ijara fon vazifalari (Celery beat) — M7.6.

`auto_cancel_stale_bookings` — owner `BOOKING_AUTO_CANCEL_HOURS` (default 24)
ichida tasdiqlamagan PENDING ijaralarni avtomatik bekor qiladi. Bu tizim-yo'li:
`cancel_booking` servisidan ATAYLAB foydalanmaydi (u amaldagi user talab
qiladi); shunchaki status-guard bilan atomar yangilanadi, so'ng renter'ga push.

PENDING'da zalog hali bloklanmagan (hold faqat confirm'da) — release kerak
emas; himoya uchun deposit_status baribir tekshiriladi (NONE bo'lmasa faqat
log warning — pul oqimiga tegilmaydi, reconciliation/admin ko'rib chiqadi).
"""
import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.payments.models import DepositStatus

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
            if booking.payment.deposit_status != DepositStatus.NONE:
                # PENDING'da hold bo'lmasligi kerak — kutilmagan holat, faqat log.
                logger.warning(
                    "auto-cancel: booking %s PENDING, lekin deposit_status=%s",
                    booking.id,
                    booking.payment.deposit_status,
                )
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

    if cancelled:
        logger.info("auto-cancel: %s ta eskirgan PENDING ijara bekor qilindi", cancelled)
    return {"cancelled": cancelled}
