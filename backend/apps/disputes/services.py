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
    booking = Booking.objects.select_for_update().select_related("payment").get(pk=booking.pk)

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

    Tashqi refund (release) chaqiruvi dispute-lock ichida bo'lmasligi uchun uch
    fazaga bo'lingan (A1): validatsiya → locksiz refund → yakuniy yozuv.
    """
    # Faza 1: qisqa lock — validatsiya (tashqi chaqiruv YO'Q)
    with transaction.atomic():
        dispute = (
            Dispute.objects.select_for_update(of=("self",))
            .select_related("booking", "booking__payment")
            .get(pk=dispute.pk)
        )
        if dispute.status != DisputeStatus.PENDING:
            raise DisputeError("Nizo allaqachon hal qilingan.")
        if outcome not in _OUTCOME_STATUS:
            raise DomainError("Noto'g'ri natija turi.", code="invalid_outcome")
        payment = dispute.booking.payment

    # Faza 2: tashqi refund — HECH QANDAY lock ushlanmaydi (idempotent)
    if outcome == "release":
        refund_captured_deposit(payment)

    # Faza 3: qisqa lock — yakuniy yozuv + double-check
    with transaction.atomic():
        dispute = Dispute.objects.select_for_update(of=("self",)).get(pk=dispute.pk)
        if dispute.status != DisputeStatus.PENDING:
            return dispute  # boshqa admin ulgurdi (idempotent)
        dispute.status = _OUTCOME_STATUS[outcome]
        dispute.resolution = (resolution or "").strip()
        dispute.resolved_by = admin
        dispute.resolved_at = timezone.now()
        dispute.save(
            update_fields=["status", "resolution", "resolved_by", "resolved_at", "updated_at"]
        )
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
