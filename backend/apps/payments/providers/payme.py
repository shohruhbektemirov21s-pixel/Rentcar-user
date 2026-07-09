"""Payme to'lov provayderi (real integratsiya skeleti).

DIQQAT (README §11.1): Payme "hold/capture" (bloklash) modelini qo'llashini
shartnoma bosqichida tasdiqlash SHART. Agar qo'llamasa — zalog boshqacha
(masalan to'liq yechib, keyin qaytarish) amalga oshiriladi. Sozlash:
    PAYMENT_BACKEND=apps.payments.providers.payme.PaymeProvider
    PAYME_MERCHANT_ID=... PAYME_KEY=...

Webhook'lar imzo (signature) bilan tekshiriladi (README §8).
"""
from decimal import Decimal

from django.conf import settings

from .base import ChargeResult, PaymentError


class PaymeProvider:
    def __init__(self) -> None:
        self.merchant_id = getattr(settings, "PAYME_MERCHANT_ID", None)
        self.key = getattr(settings, "PAYME_KEY", None)
        if not (self.merchant_id and self.key):
            raise PaymentError("PAYME_MERCHANT_ID / PAYME_KEY sozlanmagan.")

    def authorize_deposit(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        raise PaymentError("Payme integratsiyasi hali ulanmagan (shartnoma kutilmoqda).")

    def capture_deposit(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        raise PaymentError("Payme integratsiyasi hali ulanmagan.")

    def release_deposit(self, *, reference: str, idempotency_key: str) -> ChargeResult:
        raise PaymentError("Payme integratsiyasi hali ulanmagan.")

    def charge_rent(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        raise PaymentError("Payme integratsiyasi hali ulanmagan.")
