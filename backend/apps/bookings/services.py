"""Ijara biznes-mantiqi — holat mashinasi va zalog bilan bog'lanish.

Barcha o'tishlar shu yerda; noto'g'ri o'tish `InvalidTransition` beradi.
Zalog amallari payments.services (idempotent) orqali chaqiriladi.
"""
from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from apps.cars.models import Car, CarBlockedDate, CarStatus
from apps.common.exceptions import DomainError
from apps.incidents.models import Incident, IncidentType
from apps.payments.models import DepositStatus, Payment, Provider, RentStatus
from apps.payments.services import (
    charge_rent,
    create_payout_for_booking,
    hold_deposit,
    settle_deposit,
)

from .models import Booking, BookingStatus, InspectionPhase, InspectionPhoto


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
    if _has_blocked_overlap(car, start_date, end_date):
        raise BookingConflict("Mashina tanlangan sanalarga owner tomonidan band qilingan.")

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


def _has_blocked_overlap(car: Car, start_date: date, end_date: date) -> bool:
    """Owner band qilgan (CarBlockedDate) oraliq bilan kesishuv bormi (M7.5)?"""
    return CarBlockedDate.objects.filter(
        car=car, start_date__lte=end_date, end_date__gte=start_date
    ).exists()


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
        if _has_blocked_overlap(car, booking.start_date, booking.end_date):
            # Owner PENDING paytida shu oraliqni band qilib qo'ygan bo'lishi mumkin.
            raise BookingConflict("Mashina tanlangan sanalarga owner tomonidan band qilingan.")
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
    _notify_booking(
        booking.renter_id, "Ijara tasdiqlandi", "Egasi ijarangizni tasdiqladi.", booking
    )
    return booking


def start_booking(booking: Booking, *, by_user) -> Booking:
    """Mashina topshirildi: confirmed → active. Ijara haqi SHU bosqichda yechiladi.

    Holat avval ACTIVE'ga o'tkaziladi (intent — shundan keyin cancel mumkin
    emas, ya'ni "haq yechildi-yu ijara bekor bo'ldi" oralig'i yo'q), tashqi
    `charge_rent` esa lock tashqarisida (A1). Charge yiqilsa booking ACTIVE,
    rent PENDING qoladi — xuddi shu amalni qayta chaqirish faqat charge'ni
    qayta uradi (idempotent retry); return ham himoya to'ri sifatida yechadi.
    """
    # Faza 1: qisqa lock — guard + intent (tashqi chaqiruv YO'Q)
    with transaction.atomic():
        booking = _lock(booking)
        _require_owner(booking, by_user)
        retry_charge = (
            booking.status == BookingStatus.ACTIVE
            and booking.payment.rent_status != RentStatus.PAID
        )
        if not retry_charge:
            _require(booking.status, {BookingStatus.CONFIRMED})
            if timezone.localdate() < booking.start_date:
                raise InvalidTransition(
                    "Ijarani boshlanish sanasidan oldin faollashtirib bo'lmaydi."
                )
            booking.status = BookingStatus.ACTIVE
            booking.save(update_fields=["status", "updated_at"])
        payment = booking.payment

    # Faza 2: ijara haqini yechish — HECH QANDAY lock ushlanmaydi (idempotent)
    charge_rent(payment)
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

    # Faza 2: tashqi chaqiruvlar — HECH QANDAY lock ushlanmaydi (idempotent).
    # charge_rent — himoya to'ri: start'dagi charge yiqilgan bo'lsa ham ijara
    # haqi kechi bilan shu yerda yechiladi (COMPLETED ⇒ rent PAID invarianti,
    # aks holda payout yig'ilmagan pulga yozilardi).
    charge_rent(payment)
    settle_deposit(payment, deduction=deduction)

    # Faza 3: qisqa lock — holatni yakunlash (idempotent)
    with transaction.atomic():
        booking = _lock(booking)
        if booking.status != BookingStatus.ACTIVE:
            return booking  # allaqachon yakunlangan
        booking.status = BookingStatus.COMPLETED
        booking.save(update_fields=["status", "updated_at"])
        Car.objects.filter(pk=booking.car_id).update(status=CarStatus.AVAILABLE)
        # Owner uchun payout yozuvi (M7.3) — idempotent (OneToOne + get_or_create),
        # faqat DB yozuvi (tashqi chaqiruv yo'q), shu tranzaksiyada atomar.
        create_payout_for_booking(booking)
    dep = booking.payment.deposit_status
    body = (
        "Zalog to'liq qaytarildi."
        if dep == DepositStatus.RELEASED
        else "Zalogdan ushlab qolindi — batafsil ilovada."
    )
    _notify_booking(booking.renter_id, "Ijara yakunlandi", body, booking)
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
        # Mashinani faqat SHU booking band qilgan bo'lsa (CONFIRMED) bo'shatamiz.
        # PENDING mashinani band qilmagan — unga tegilsa, parallel CONFIRMED
        # ijaradagi mashina qayta listing'ga chiqib qolardi.
        frees_car = booking.status == BookingStatus.CONFIRMED
        payment = booking.payment
        booking.status = BookingStatus.CANCELLED
        booking.save(update_fields=["status", "updated_at"])
        if frees_car:
            Car.objects.filter(pk=booking.car_id).update(status=CarStatus.AVAILABLE)

    # Faza 2: tashqi release — HECH QANDAY lock ushlanmaydi (idempotent)
    if needs_release:
        settle_deposit(payment, deduction=Decimal("0"))
    # Bekor qilmagan tomonni xabardor qilamiz.
    peer_id = booking.car.owner_id if by_user.id == booking.renter_id else booking.renter_id
    _notify_booking(peer_id, "Ijara bekor qilindi", "Ijara bekor qilindi.", booking)
    return booking


# Qaysi fazada booking qaysi holatda bo'lishi shart (M7.2).
_PHASE_REQUIRED_STATUS = {
    InspectionPhase.PRE: BookingStatus.CONFIRMED,  # topshirishdan oldin
    InspectionPhase.POST: BookingStatus.ACTIVE,  # qaytarish paytida
}


@transaction.atomic
def add_inspection_photo(
    booking: Booking, *, by_user, phase: str, slot: int, image, odometer_km: int | None = None
) -> tuple[InspectionPhoto, bool]:
    """Ko'rik rasmini yuklaydi (M7.2). Qaytaradi: (photo, created).

    Bir xil (phase, slot) qayta yuklansa — eski rasm fayli o'chirilib,
    yozuv yangisi bilan ALMASHTIRILADI (created=False → API 200).
    """
    booking = _lock(booking)
    if by_user.id not in (booking.renter_id, booking.car.owner_id):
        raise DomainError("Rasmni faqat ijara ishtirokchisi yuklaydi.", code="forbidden")

    required = _PHASE_REQUIRED_STATUS.get(phase)
    if required is None:
        raise DomainError("Noto'g'ri faza.", code="invalid_phase")
    _require(booking.status, {required})

    existing = booking.inspection_photos.filter(phase=phase, slot=slot).first()
    if existing is not None:
        existing.image.delete(save=False)  # eski faylni diskdan o'chiramiz
        existing.image = image
        existing.odometer_km = odometer_km
        existing.uploaded_by = by_user
        existing.save(update_fields=["image", "odometer_km", "uploaded_by", "updated_at"])
        return existing, False

    photo = InspectionPhoto.objects.create(
        booking=booking,
        uploaded_by=by_user,
        phase=phase,
        slot=slot,
        image=image,
        odometer_km=odometer_km,
    )
    return photo, True


def _notify_booking(user_id, title: str, body: str, booking: Booking) -> None:
    """Ijara hodisasi bo'yicha push (Celery orqali; commit'dan keyin)."""
    from apps.notifications.services import notify_user

    notify_user(
        user_id, title=title, body=body, data={"type": "booking", "booking": str(booking.id)}
    )


def _lock(booking: Booking) -> Booking:
    # `of=("self",)` — faqat Booking qatorini bloklaymiz. Car/payment qatorlari
    # select_related orqali O'QILADI, lekin BLOKLANMAYDI: aks holda bitta sekin
    # booking o'sha mashinaga qaragan barcha operatsiyani muzlatardi.
    return (
        Booking.objects.select_for_update(of=("self",))
        .select_related("car", "payment")
        .get(pk=booking.pk)
    )
