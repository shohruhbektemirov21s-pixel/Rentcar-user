"""Soxta to'lov provayderi — dev/testlar uchun.

Har doim muvaffaqiyatli; provayder tranzaksiya ID'sini `idempotency_key`
asosida deterministik yasaydi (idempotentlikni sinash uchun) va chaqiruvlarni
`calls` ro'yxatida qayd etadi (testlarda kalitlarni tekshirish uchun).
"""
from decimal import Decimal

from .base import ChargeResult


class FakePaymentProvider:
    fail_next: bool = False  # testlarda xatoni simulyatsiya qilish uchun
    calls: list[tuple[str, str]] = []  # (method, idempotency_key)

    def _maybe_fail(self):
        if type(self).fail_next:
            type(self).fail_next = False
            from .base import PaymentError

            raise PaymentError("Simulyatsiya qilingan to'lov xatosi.")

    def _result(self, method: str, idempotency_key: str, raw: dict) -> ChargeResult:
        self._maybe_fail()
        type(self).calls.append((method, idempotency_key))
        return ChargeResult(transaction_id=f"{method}-{idempotency_key}", raw=raw)

    def authorize_deposit(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        return self._result("hold", idempotency_key, {"amount": str(amount)})

    def capture_deposit(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        return self._result("cap", idempotency_key, {"amount": str(amount)})

    def release_deposit(self, *, reference: str, idempotency_key: str) -> ChargeResult:
        return self._result("rel", idempotency_key, {})

    def charge_rent(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        return self._result("rent", idempotency_key, {"amount": str(amount)})
