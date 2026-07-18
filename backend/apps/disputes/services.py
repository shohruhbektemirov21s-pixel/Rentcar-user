"""Nizo (dispute) biznes-mantiqi (M5).

Qoidalar:
- Ijarachi nizo ocha oladi faqat: booking `completed` VA zalog `captured`
  bo'lsa; bir bookingga bir vaqtda bitta `pending` nizo.
- Admin hal qiladi: `release` (zalog qaytariladi — payments.services orqali,
  idempotent), `capture` (o'zgarishsiz), `reject`. Har hal qilishda audit
  maydonlari yoziladi.
"""
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.bookings.models import Booking, BookingStatus
from apps.common.exceptions import DomainError
from apps.payments.models import DepositStatus
from apps.payments.services import refund_captured_deposit

from .models import Dispute, DisputeStatus, DisputeType

# Admin `resolve` outcome → yakuniy dispute holati.
_OUTCOME_STATUS = {
    "release": DisputeStatus.RESOLVED_RELEASE,
    "capture": DisputeStatus.RESOLVED_CAPTURE,
    "reject": DisputeStatus.REJECTED,
}


class DisputeError(DomainError):
    default_code = "dispute_error"
    default_detail = "Nizo amali bajarilmadi."


@transaction.atomic
def open_dispute(
    *,
    booking: Booking,
    user,
    reason: str,
    type: str = DisputeType.DEPOSIT,
    image=None,
) -> Dispute:
    """Ijarachi zalog ushlanishiga e'tiroz bildiradi.

    M7.4: `type` (default `deposit` — mavjud oqim buzilmaydi) va ixtiyoriy
    dalil-rasm (`image`) qabul qilinadi.
    """
    # of=("self",): faqat booking qatori lock qilinadi — reverse-O2O `payment`
    # nullable outer join bo'lgani uchun Postgres uni FOR UPDATE qila olmaydi.
    booking = (
        Booking.objects.select_for_update(of=("self",))
        .select_related("payment")
        .get(pk=booking.pk)
    )

    if booking.renter_id != user.id:
        raise DomainError("Nizoni faqat ijarachi ochadi.", code="forbidden")
    if booking.status != BookingStatus.COMPLETED:
        raise DisputeError("Nizo faqat yakunlangan ijara uchun ochiladi.")

    payment = getattr(booking, "payment", None)
    if payment is None or payment.deposit_status != DepositStatus.CAPTURED:
        raise DisputeError("Nizo faqat zalog ushlangan bo'lsa ochiladi.")

    reason = (reason or "").strip()
    if not reason:
        raise DomainError("Sabab kiritilishi shart.", code="invalid")

    if booking.disputes.filter(status=DisputeStatus.PENDING).exists():
        raise DisputeError("Bu ijara uchun allaqachon ochiq nizo mavjud.")

    if type not in DisputeType.values:
        raise DomainError("Noto'g'ri nizo turi.", code="invalid_type")

    try:
        return Dispute.objects.create(
            booking=booking, opened_by=user, reason=reason, type=type, image=image
        )
    except IntegrityError as exc:  # poyga sharoitida unique constraint himoyasi
        raise DisputeError("Bu ijara uchun allaqachon ochiq nizo mavjud.") from exc


def resolve_dispute(*, dispute: Dispute, admin, outcome: str, resolution: str = "") -> Dispute:
    """Admin nizoni hal qiladi. `outcome` ∈ {release, capture, reject}.

    Nizo avval lock ostida CLAIM qilinadi (yakuniy holat yoziladi) — ikki admin
    bir vaqtda qarama-qarshi qaror bersa faqat bittasi yutadi, ikkinchisi xato
    oladi va yutgan qarorga zid refund BAJARILMAYDI. Tashqi refund lock
    tashqarisida (A1); u yiqilsa nizo `resolved_release` + zalog CAPTURED bo'lib
    qoladi — xuddi shu `release` outcome bilan qayta chaqirish faqat refundni
    qayta uradi (idempotent retry).
    """
    if outcome not in _OUTCOME_STATUS:
        raise DomainError("Noto'g'ri natija turi.", code="invalid_outcome")

    # Faza 1: qisqa lock — nizoni claim qilish (tashqi chaqiruv YO'Q)
    with transaction.atomic():
        dispute = (
            Dispute.objects.select_for_update(of=("self",))
            .select_related("booking", "booking__payment")
            .get(pk=dispute.pk)
        )
        payment = dispute.booking.payment
        if dispute.status != DisputeStatus.PENDING:
            # Retry yo'li: `release` deb hal qilingan, lekin refund o'tmagan.
            refund_incomplete = (
                dispute.status == DisputeStatus.RESOLVED_RELEASE
                and outcome == "release"
                and payment.deposit_status == DepositStatus.CAPTURED
            )
            if not refund_incomplete:
                raise DisputeError("Nizo allaqachon hal qilingan.")
        else:
            dispute.status = _OUTCOME_STATUS[outcome]
            dispute.resolution = (resolution or "").strip()
            dispute.resolved_by = admin
            dispute.resolved_at = timezone.now()
            dispute.save(
                update_fields=[
                    "status", "resolution", "resolved_by", "resolved_at", "updated_at"
                ]
            )

    # Faza 2: tashqi refund — HECH QANDAY lock ushlanmaydi (idempotent)
    if outcome == "release":
        refund_captured_deposit(payment)
    return dispute


def list_disputes_for(user):
    """Admin — barcha nizolar; oddiy user — o'zi ishtirok etgan booking nizolari."""
    queryset = Dispute.objects.select_related(
        "booking", "booking__renter", "booking__car", "booking__car__owner", "opened_by"
    )
    if is_admin(user):
        return queryset
    from django.db.models import Q

    return queryset.filter(Q(booking__renter=user) | Q(booking__car__owner=user))


def is_admin(user) -> bool:
    return bool(user.is_staff or getattr(user, "role", None) == "admin")
