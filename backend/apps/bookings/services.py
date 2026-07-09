"""Ijara biznes-mantiqi — holat mashinasi va zalog bilan bog'lanish.

Barcha o'tishlar shu yerda; noto'g'ri o'tish `InvalidTransition` beradi.
Zalog amallari payments.services (idempotent) orqali chaqiriladi.
"""
from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from apps.cars.models import Car, CarStatus
from apps.common.exceptions import DomainError
from apps.incidents.models import Incident, IncidentType
from apps.payments.models import DepositStatus, Payment, Provider
from apps.payments.services import hold_deposit, settle_deposit

from .models import Booking, BookingStatus


class InvalidTransition(DomainError):
    default_code = "invalid_transition"
    default_detail = "Ijara holati bu amalga ruxsat bermaydi."


class BookingConflict(DomainError):
    default_code = "booking_conflict"
    default_detail = "Mashina tanlangan sanalarga band."


def _require(status: str, allowed: set[str]) -> None:
    if status not in allowed:
        raise InvalidTransition(f"Joriy holat '{status}' — ruxsat etilgan: {sorted(allowed)}.")


def _require_owner(booking: Booking, user) -> None:
    if booking.car.owner_id != user.id:
        raise DomainError("Bu amalni faqat mashina egasi bajaradi.", code="forbidden")


@transaction.atomic
def create_booking(*, renter, car: Car, start_date: date, end_date: date) -> Booking:
    if not renter.can_rent:
        raise DomainError(
            "Ijara olish uchun avval MyID orqali tasdiqlaning.", code="kyc_required"
        )
    if end_date < start_date:
        raise DomainError("Tugash sanasi boshlanishdan oldin bo'lolmaydi.", code="invalid_dates")
    if start_date < timezone.localdate():
        raise DomainError("O'tgan sanaga ijara olib bo'lmaydi.", code="invalid_dates")

    car = Car.objects.select_for_update().get(pk=car.pk)
    if car.status != CarStatus.AVAILABLE:
        raise BookingConflict("Mashina hozir mavjud emas.")
    if _has_overlap(car, start_date, end_date):
        raise BookingConflict

    days = (end_date - start_date).days + 1
    total_price = (car.price_per_day * days).quantize(Decimal("0.01"))
    deposit = car.effective_deposit

    booking = Booking.objects.create(
        renter=renter,
        car=car,
        start_date=start_date,
        end_date=end_date,
        total_price=total_price,
        deposit_amount=deposit,
        status=BookingStatus.PENDING,
    )
    Payment.objects.create(
        booking=booking,
        provider=Provider.FAKE,
        rent_amount=total_price,
        deposit_amount=deposit,
    )
    return booking


def _has_overlap(
    car: Car, start_date: date, end_date: date, *, exclude_pk=None
) -> bool:
    qs = Booking.objects.filter(
        car=car,
        status__in=[BookingStatus.CONFIRMED, BookingStatus.ACTIVE],
        start_date__lte=end_date,
        end_date__gte=start_date,
    )
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    return qs.exists()


def confirm_booking(booking: Booking, *, by_user) -> Booking:
    """Owner tasdiqlaydi → zalog BLOKLANADI (HELD), mashina ijaraga o'tadi.

    Tashqi `hold_deposit` chaqiruvi hech qanday booking-lock ichida bo'lmasligi
    uchun uch fazaga bo'lingan (A1). Ikki himoya qatlami bilan (Fix #1):

    - Faza 1: mashina qatorini lock qilib, overlap va mavjudlikni QAYTA
      tekshiramiz — bu `hold_deposit`gacha bo'lgani uchun ortiqcha zalog
      bloklanmaydi (odatiy holat, arzon guard).
    - Faza 3: DB darajasidagi `booking_no_overlap` EXCLUDE constraint yakuniy
      backstop — fazalar orasidagi race'da boshqa booking oldin tasdiqlansa,
      `IntegrityError` beriladi. Har ikki holatda ushlangan zalog qaytariladi.
    """
    # Faza 1: qisqa lock — egalik + holat + overlap/mavjudlik guardi
    with transaction.atomic():
        booking = _lock(booking)
        _require_owner(booking, by_user)
        _require(booking.status, {BookingStatus.PENDING})
        # Bir mashinaga bir vaqtdagi confirm'larni serializatsiya qilamiz.
        car = Car.objects.select_for_update().get(pk=booking.car_id)
        if car.status != CarStatus.AVAILABLE:
            raise BookingConflict("Mashina hozir mavjud emas.")
        if _has_overlap(car, booking.start_date, booking.end_date, exclude_pk=booking.pk):
            raise BookingConflict
        payment = booking.payment

    # Faza 2: tashqi hold — HECH QANDAY lock ushlanmaydi (idempotent)
    hold_deposit(payment)

    # Faza 3: qisqa lock — holatni yakunlash + DB constraint backstop
    conflict = False
    try:
        with transaction.atomic():
            booking = _lock(booking)
            if booking.status == BookingStatus.CONFIRMED:
                return booking  # boshqa parallel confirm ulgurdi (idempotent)
            if booking.status != BookingStatus.PENDING:
                conflict = True  # faza 2 davomida bekor qilingan
            else:
                booking.status = BookingStatus.CONFIRMED
                booking.save(update_fields=["status", "updated_at"])
                Car.objects.filter(pk=booking.car_id).update(status=CarStatus.RENTED)
    except IntegrityError:
        # booking_no_overlap EXCLUDE — race'da boshqa booking oldin confirmed bo'ldi
        conflict = True

    if conflict:
        # Bu booking race'da yutqazdi — uni bekor qilamiz (aks holda keyin qayta
        # confirm qilinsa, zalog RELEASED bo'lgani uchun hold fast-path uni qayta
        # bloklamaydi va pulsiz CONFIRMED bo'lib qolardi). Mashinaga tegmaymiz —
        # u yutgan booking ixtiyorida.
        with transaction.atomic():
            booking = _lock(booking)
            if booking.status == BookingStatus.PENDING:
                booking.status = BookingStatus.CANCELLED
                booking.save(update_fields=["status", "updated_at"])
        # Ushlangan zalogni qaytaramiz (locksiz, idempotent)
        settle_deposit(payment, deduction=Decimal("0"))
        raise BookingConflict("Ijara tasdiqlab bo'lmadi; zalog qaytarildi.")
    return booking


@transaction.atomic
def start_booking(booking: Booking, *, by_user) -> Booking:
    """Mashina topshirildi: confirmed → active."""
    booking = _lock(booking)
    _require_owner(booking, by_user)
    _require(booking.status, {BookingStatus.CONFIRMED})
    booking.status = BookingStatus.ACTIVE
    booking.save(update_fields=["status", "updated_at"])
    return booking


@transaction.atomic
def add_incident(
    booking: Booking, *, by_user, type: str, amount, description: str = ""
) -> Incident:
    """Zarar/jarima kiritish (qaytarishdan oldin). Zalog return paytida yakunlanadi."""
    booking = _lock(booking)
    _require_owner(booking, by_user)
    _require(booking.status, {BookingStatus.ACTIVE})
    if type not in IncidentType.values:
        raise DomainError("Noto'g'ri incident turi.", code="invalid_type")
    return Incident.objects.create(
        booking=booking,
        type=type,
        amount=amount,
        description=description,
        created_by=by_user,
    )


def return_booking(booking: Booking, *, by_user) -> Booking:
    """Mashina qaytarildi → zalog yakunlanadi (README §6.1):

    - incident yo'q  → zalog to'liq RELEASED
    - incident bor   → yig'indi (zalogdan oshmagan holda) CAPTURED, qolgani ozod
    So'ng ijara COMPLETED, mashina yana AVAILABLE.

    Tashqi settle chaqiruvi booking-lock tashqarisida (A1).
    """
    # Faza 1: qisqa lock — guard + deduction snapshot (tashqi chaqiruv YO'Q)
    with transaction.atomic():
        booking = _lock(booking)
        _require_owner(booking, by_user)
        _require(booking.status, {BookingStatus.ACTIVE})
        deduction = booking.incidents.aggregate(total=Sum("amount"))["total"] or Decimal("0")
        payment = booking.payment

    # Faza 2: tashqi settle — HECH QANDAY lock ushlanmaydi (idempotent)
    settle_deposit(payment, deduction=deduction)

    # Faza 3: qisqa lock — holatni yakunlash (idempotent)
    with transaction.atomic():
        booking = _lock(booking)
        if booking.status != BookingStatus.ACTIVE:
            return booking  # allaqachon yakunlangan
        booking.status = BookingStatus.COMPLETED
        booking.save(update_fields=["status", "updated_at"])
        Car.objects.filter(pk=booking.car_id).update(status=CarStatus.AVAILABLE)
    return booking


def cancel_booking(booking: Booking, *, by_user) -> Booking:
    """Bekor qilish. Zalog bloklangan bo'lsa — ozod qilinadi.

    Holat o'zgarishi avval qayd etiladi (intent), tashqi release esa
    booking-lock tashqarisida bajariladi (A1). Release yiqilsa — zalog HELD
    qoladi va reconciliation (A2) qayta uradi; lock baribir ushlanmaydi.
    """
    # Faza 1: qisqa lock — guard + holatni qayd etish (tashqi chaqiruv YO'Q)
    with transaction.atomic():
        booking = _lock(booking)
        if by_user.id not in (booking.renter_id, booking.car.owner_id):
            raise DomainError("Bekor qilishga ruxsat yo'q.", code="forbidden")
        _require(booking.status, {BookingStatus.PENDING, BookingStatus.CONFIRMED})
        needs_release = booking.payment.deposit_status == DepositStatus.HELD
        payment = booking.payment
        booking.status = BookingStatus.CANCELLED
        booking.save(update_fields=["status", "updated_at"])
        Car.objects.filter(pk=booking.car_id).update(status=CarStatus.AVAILABLE)

    # Faza 2: tashqi release — HECH QANDAY lock ushlanmaydi (idempotent)
    if needs_release:
        settle_deposit(payment, deduction=Decimal("0"))
    return booking


def _lock(booking: Booking) -> Booking:
    # `of=("self",)` — faqat Booking qatorini bloklaymiz. Car/payment qatorlari
    # select_related orqali O'QILADI, lekin BLOKLANMAYDI: aks holda bitta sekin
    # booking o'sha mashinaga qaragan barcha operatsiyani muzlatardi.
    return (
        Booking.objects.select_for_update(of=("self",))
        .select_related("car", "payment")
        .get(pk=booking.pk)
    )
