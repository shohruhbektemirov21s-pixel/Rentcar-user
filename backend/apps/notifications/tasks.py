"""Bildirishnoma fon vazifalari (Celery).

SMS so'rov yo'lidan (request path) va DB tranzaksiyasidan chiqarildi (A3):
real Eskiz gateway 1–3s javob beradi — buni HTTP worker'da kutish login
oqimini tiqadi va tranzaksiyani ochiq ushlaydi. Endi enqueue non-blocking,
yuborish worker'da bo'ladi. Dev/test'da `CELERY_TASK_ALWAYS_EAGER=True`
bo'lgani uchun task inline ishlaydi (soxta provayder outbox'ga yozadi).
"""
from celery import shared_task

from .sms import SmsMessage, get_sms_provider
from .sms.base import SmsError


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=15,
    retry_backoff=True,
    acks_late=True,
)
def send_sms(self, phone: str, text: str) -> str:
    """SMS yuboradi; provayder xatosida eksponensial backoff bilan qayta uradi."""
    try:
        return get_sms_provider().send(SmsMessage(phone=phone, text=text))
    except SmsError as exc:
        raise self.retry(exc=exc) from exc
