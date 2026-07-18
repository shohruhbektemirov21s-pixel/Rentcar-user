"""Zalog/to'lov biznes-mantiqi — idempotent, saga-himoyali, lock-safe.

Uch xavfsizlik qatlami (backend auditi A1–A2):

1. Lock-safe (A1): tashqi provayder chaqiruvi HECH QACHON DB row-lock ichida
   bo'lmaydi. Har amal uch fazada: (a) locksiz idempotentlik tekshiruvi;
   (b) tashqi chaqiruv — locksiz; (c) qisqa `atomic` — faqat DB, `select_for_update`
   double-check bilan. Bu "chatting with a stranger while holding the lock"
   anti-patternini yo'q qiladi.

2. Amal bo'yicha idempotentlik (A2/#2): har provayder chaqiruvi AMALGA xos
   yagona kalit oladi (`hold:{booking}`, `capture:{booking}`, ...). Bir xil
   `reference` (booking) bo'yicha bir nechta har xil amal bir-biriga
   chalkashmaydi. Kalit `PaymentEvent.idempotency_key`da (unique) saqlanadi.

3. Saga / outbox (A2/#3): provayder chaqiruvidan OLDIN `PENDING` `PaymentEvent`
   yoziladi (o'z tranzaksiyasida commit qilinadi). Chaqiruv + DB yozuvi
   muvaffaqiyatli bo'lsa `CONFIRMED`, provayder xato bersa `FAILED`. Agar
   chaqiruv muvaffaqiyatli, ammo DB commit yiqilsa — `PENDING` yozuv qoladi va
   `reconcile_pending_payments` (tasks.py) uni topib, holatni provayder bilan
   solishtirib tuzatadi. Shu bilan "pul bloklangan, DB'da yo'q" (orphaned hold)
   yopiladi.
"""
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import (
    DepositStatus,
    EventStatus,
    Payment,
    PaymentEvent,
    Payout,
    PayoutStatus,
    RentStatus,
)
from .providers import ChargeResult, PaymentError, get_payment_provider


def _fresh(payment: Payment) -> Payment:
    """Locksiz yangi o'qish — fast-path idempotentlik uchun (tranzaksiyasiz)."""
    return Payment.objects.get(pk=payment.pk)


def _begin(
    payment: Payment, kind: str, idempotency_key: str, amount: Decimal | None
) -> PaymentEvent:
    """Provayder chaqiruvidan OLDIN PENDING yozuvni commit qiladi (saga intent).

    `idempotency_key` unique — takror chaqiruvda mavjud yozuv qaytariladi
    (double-authorize'ni bloklaydi). Bu funksiya hech qanday ochiq atomic ichida
    chaqirilmaydi: yozuv darhol commit bo'lishi shart, aks holda crash'da intent
    yo'qoladi.
    """
    event, _ = PaymentEvent.objects.get_or_create(
        idempotency_key=idempotency_key,
        defaults={
            "payment": payment,
            "kind": kind,
            "amount": amount,
            "status": EventStatus.PENDING,
        },
    )
    return event


def _confirm(event: PaymentEvent, result: ChargeResult) -> None:
    event.status = EventStatus.CONFIRMED
    event.transaction_id = result.transaction_id
    event.raw = result.raw
    event.save(update_fields=["status", "transaction_id", "raw", "updated_at"])


def _fail(event: PaymentEvent) -> None:
    event.status = EventStatus.FAILED
    event.save(update_fields=["status", "updated_at"])


def hold_deposit(payment: Payment) -> Payment:
    """Zalogni bloklaydi (HELD). Idempotent, saga-himoyali va lock-safe."""
    # 1) Locksiz fast-path
    payment = _fresh(payment)
    if payment.deposit_status != DepositStatus.NONE:
        return payment  # allaqachon held/captured/released

    idem = f"hold:{payment.booking_id}"
    event = _begin(payment, "authorize", idem, payment.deposit_amount)

    # 2) Tashqi chaqiruv — LOCKSIZ (amal bo'yicha idempotentlik kaliti bilan)
    try:
        result = get_payment_provider().authorize_deposit(
            reference=str(payment.booking_id),
            amount=payment.deposit_amount,
            idempotency_key=idem,
        )
    except PaymentError:
        _fail(event)
        raise

    # 3) Qisqa atomic — faqat DB, tarmoq yo'q
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.deposit_status != DepositStatus.NONE:  # race double-check
            _confirm(event, result)  # provayder chaqiruvi baribir bajarildi
            return payment
        payment.deposit_status = DepositStatus.HELD
        payment.hold_txn_id = result.transaction_id
        payment.save(update_fields=["deposit_status", "hold_txn_id", "updated_at"])
        _confirm(event, result)
    return payment


def settle_deposit(payment: Payment, *, deduction: Decimal) -> Payment:
    """Qaytarishda zalogni yakunlaydi (faqat HELD holatidan, idempotent).

    deduction == 0  → to'liq RELEASED
    deduction  > 0  → deduction (zalogdan oshmagan holda) CAPTURED, qolgani ozod
    """
    # 1) Locksiz fast-path
    payment = _fresh(payment)
    if payment.deposit_status != DepositStatus.HELD:
        return payment  # allaqachon yakunlangan

    provider = get_payment_provider()
    deduction = max(Decimal("0"), min(deduction, payment.deposit_amount))

    if deduction <= 0:
        idem = f"release:{payment.booking_id}"
        event = _begin(payment, "release", idem, Decimal("0"))
        new_status, captured = DepositStatus.RELEASED, None
        call = lambda: provider.release_deposit(  # noqa: E731
            reference=str(payment.booking_id), idempotency_key=idem
        )
    else:
        idem = f"capture:{payment.booking_id}"
        event = _begin(payment, "capture", idem, deduction)
        if event.amount != deduction:
            # Takroriy urinishda summa qayta hisoblangan (masalan, orada yangi
            # incident qo'shilgan). Kalit amount'siz bo'lgani uchun kalit↔summa
            # mosligini event orqali ushlab turamiz:
            if event.status == EventStatus.FAILED:
                # Provayder oldingi summani bajarmagan — intentni yangilaymiz.
                event.amount = deduction
                event.status = EventStatus.PENDING
                event.save(update_fields=["amount", "status", "updated_at"])
            else:
                # PENDING (in-doubt): provayder ESKI summa bilan chaqirilgan
                # bo'lishi mumkin va kalit bo'yicha replay o'sha natijani
                # qaytaradi — birinchi intent g'olib, DB ham shunga yoziladi.
                deduction = event.amount
        new_status, captured = DepositStatus.CAPTURED, deduction
        call = lambda: provider.capture_deposit(  # noqa: E731
            reference=str(payment.booking_id), amount=deduction, idempotency_key=idem
        )

    # 2) Tashqi chaqiruv — LOCKSIZ
    try:
        result = call()
    except PaymentError:
        _fail(event)
        raise

    # 3) Qisqa atomic — faqat DB
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.deposit_status != DepositStatus.HELD:  # race double-check
            _confirm(event, result)
            return payment
        payment.deposit_status = new_status
        if captured is not None:
            payment.deposit_captured = captured
        payment.capture_txn_id = result.transaction_id
        payment.save(
            update_fields=["deposit_status", "deposit_captured", "capture_txn_id", "updated_at"]
        )
        _confirm(event, result)
    return payment


def refund_captured_deposit(payment: Payment) -> Payment:
    """Ushlangan (CAPTURED) zalogni ijarachiga qaytaradi — dispute `release` uchun.

    Faqat CAPTURED → RELEASED (idempotent). Tashqi release chaqiruvi locksiz.
    """
    # 1) Locksiz fast-path
    payment = _fresh(payment)
    if payment.deposit_status != DepositStatus.CAPTURED:
        return payment  # held/released/none — qaytariladigan capture yo'q

    idem = f"refund:{payment.booking_id}"
    event = _begin(payment, "refund", idem, Decimal("0"))

    # 2) Tashqi chaqiruv — LOCKSIZ
    try:
        result = get_payment_provider().release_deposit(
            reference=str(payment.booking_id), idempotency_key=idem
        )
    except PaymentError:
        _fail(event)
        raise

    # 3) Qisqa atomic — faqat DB
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.deposit_status != DepositStatus.CAPTURED:  # race double-check
            _confirm(event, result)
            return payment
        payment.deposit_status = DepositStatus.RELEASED
        payment.deposit_captured = Decimal("0")
        payment.capture_txn_id = result.transaction_id
        payment.save(
            update_fields=["deposit_status", "deposit_captured", "capture_txn_id", "updated_at"]
        )
        _confirm(event, result)
    return payment


def charge_rent(payment: Payment) -> Payment:
    """Ijara summasini yechadi. Idempotent, saga-himoyali va lock-safe."""
    # 1) Locksiz fast-path
    payment = _fresh(payment)
    if payment.rent_status == RentStatus.PAID:
        return payment

    idem = f"rent:{payment.booking_id}"
    event = _begin(payment, "charge_rent", idem, payment.rent_amount)

    # 2) Tashqi chaqiruv — LOCKSIZ
    try:
        result = get_payment_provider().charge_rent(
            reference=str(payment.booking_id),
            amount=payment.rent_amount,
            idempotency_key=idem,
        )
    except PaymentError:
        _fail(event)
        raise

    # 3) Qisqa atomic — faqat DB
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.rent_status == RentStatus.PAID:  # race double-check
            _confirm(event, result)
            return payment
        payment.rent_status = RentStatus.PAID
        payment.save(update_fields=["rent_status", "updated_at"])
        _confirm(event, result)
    return payment


# --- Payout (M7.3) — owner'ga pul oqimi, ichki hisob-kitob ------------------


def create_payout_for_booking(booking) -> Payout:
    """COMPLETED booking uchun payout yozuvi. Idempotent (OneToOne + get_or_create).

    gross = booking.total_price (ijara summasi, zalog EMAS);
    commission = gross * PLATFORM_COMMISSION_RATE; net = gross - commission.
    Faqat DB yozuvi — tashqi chaqiruv yo'q, ochiq tranzaksiya ichida xavfsiz.
    """
    gross = booking.total_price
    commission = (gross * settings.PLATFORM_COMMISSION_RATE).quantize(Decimal("0.01"))
    payout, _ = Payout.objects.get_or_create(
        booking=booking,
        defaults={
            "owner_id": booking.car.owner_id,
            "gross_amount": gross,
            "commission_amount": commission,
            "net_amount": gross - commission,
        },
    )
    return payout


def mark_payout_paid(payout: Payout, *, admin) -> Payout:
    """Admin payout'ni to'landi deb belgilaydi. Takror chaqiruv — idempotent."""
    with transaction.atomic():
        payout = Payout.objects.select_for_update().get(pk=payout.pk)
        if payout.status == PayoutStatus.PAID:
            return payout  # allaqachon to'langan (o'zgarishsiz)
        payout.status = PayoutStatus.PAID
        payout.paid_at = timezone.now()
        payout.paid_by = admin
        payout.save(update_fields=["status", "paid_at", "paid_by", "updated_at"])
    return payout
