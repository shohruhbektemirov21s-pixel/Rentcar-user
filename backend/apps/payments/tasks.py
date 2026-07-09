"""To'lov reconciliation (A2) — saga'ning ikkinchi yarmi.

`PENDING` holatda "muzlab" qolgan `PaymentEvent`lar provayder chaqiruvi
muvaffaqiyatli bo'lib, lekin DB yozuvi (yoki confirm) yiqilganini bildiradi
("orphaned hold" xavfi). Bu task ularni topadi va idempotent tarzda hal qiladi:

  - DB holati amalni allaqachon aks ettirsa → event CONFIRMED deb belgilanadi;
  - aks ettirmasa → tegishli idempotent servis qayta uriladi (provayder
    idempotentlik kaliti tufayli ikkilangan pul bo'lmaydi);
  - bir necha urinishdan keyin ham hal bo'lmasa → xato log + qo'lda ko'rib
    chiqish uchun qoldiriladi (kelajakda alert).

Reja: Celery beat har `PAYMENT_RECONCILE_INTERVAL` (default 300s) chaqiradi.
"""
import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from .models import DepositStatus, EventStatus, PaymentEvent, RentStatus
from .providers import ChargeResult, PaymentError
from .services import (
    _confirm,
    charge_rent,
    hold_deposit,
    refund_captured_deposit,
    settle_deposit,
)

logger = logging.getLogger("apps.payments.reconcile")


def _reflects(kind: str, payment) -> bool:
    """DB holati shu amal bajarilganini ko'rsatadimi?"""
    if kind == "authorize":
        return payment.deposit_status != DepositStatus.NONE
    if kind == "capture":
        return payment.deposit_status == DepositStatus.CAPTURED
    if kind in ("release", "refund"):
        return payment.deposit_status == DepositStatus.RELEASED
    if kind == "charge_rent":
        return payment.rent_status == RentStatus.PAID
    return False


def _redrive(event: PaymentEvent) -> None:
    """Amalni idempotent servis orqali qayta uradi (kalit bir xil bo'lgani uchun xavfsiz)."""
    payment = event.payment
    kind = event.kind
    if kind == "authorize":
        hold_deposit(payment)
    elif kind == "capture":
        settle_deposit(payment, deduction=event.amount or 0)
    elif kind == "release":
        settle_deposit(payment, deduction=0)
    elif kind == "refund":
        refund_captured_deposit(payment)
    elif kind == "charge_rent":
        charge_rent(payment)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def reconcile_pending_payments(self):
    """PENDING PaymentEvent'larni hal qiladi. Har N daqiqada (Celery beat)."""
    stale_after = getattr(settings, "PAYMENT_RECONCILE_STALE_SECONDS", 120)
    cutoff = timezone.now() - timedelta(seconds=stale_after)

    stale = (
        PaymentEvent.objects.select_related("payment")
        .filter(status=EventStatus.PENDING, created_at__lt=cutoff)
        .order_by("created_at")[:200]
    )

    resolved = failed = 0
    for event in stale:
        try:
            payment = event.payment.__class__.objects.get(pk=event.payment_id)
            if _reflects(event.kind, payment):
                # DB amalni aks ettiradi, faqat event confirm bo'lmagan.
                _confirm(event, ChargeResult(transaction_id=event.transaction_id, raw=event.raw))
                resolved += 1
                continue

            _redrive(event)  # idempotent qayta urinish
            event.refresh_from_db()
            if event.status == EventStatus.CONFIRMED:
                resolved += 1
            else:
                failed += 1
                logger.warning(
                    "reconcile: event %s (%s) hal bo'lmadi, DB holati o'zgarmadi",
                    event.id, event.kind,
                )
        except PaymentError:
            failed += 1
            logger.warning("reconcile: provayder xatosi, event %s keyinroq qayta uriladi", event.id)
        except Exception:  # noqa: BLE001 — bitta yozuv butun batchni to'xtatmasin
            failed += 1
            logger.exception("reconcile: kutilmagan xato, event %s", event.id)

    logger.info("reconcile: hal qilindi=%s, qoldi=%s", resolved, failed)
    return {"resolved": resolved, "failed": failed}
