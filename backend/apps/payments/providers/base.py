"""To'lov provayderi interfeysi (port).

Zalog "authorization/capture" modeli:
  - authorize: mijoz kartasida summani BLOKLAYDI (hisobdan yechilmaydi) → HELD
  - capture:   bloklangan summadan (qisman yoki to'liq) YECHIB OLADI; qolgani ozod bo'ladi
  - release:   blokni bekor qiladi (hech narsa yechilmaydi)
Bu model Payme/Click qo'llasagina real ishlaydi (README §6.1 eslatmasi).
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class ChargeResult:
    transaction_id: str
    raw: dict


class PaymentError(Exception):
    """To'lov provayderi xatosi."""


@runtime_checkable
class PaymentProvider(Protocol):
    """To'lov provayderi porti.

    `reference` — buyurtma/booking identifikatori (provayder tomonda order id).
    `idempotency_key` — AMAL bo'yicha yagona kalit (`hold:{booking}`,
    `capture:{booking}`, ...). Ikkalasi ajratilgan: bir booking bo'yicha bir
    nechta har xil amal (hold, capture, charge_rent) bo'ladi va ular bir xil
    `reference`ni ulashadi, ammo idempotentlik uchun har biriga alohida kalit
    kerak — aks holda provayder ularni bir-biriga chalkashtirishi mumkin.
    """

    def authorize_deposit(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        """Zalogni bloklaydi (hold)."""
        ...

    def capture_deposit(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        """Bloklangan zalogdan `amount` ni yechib oladi, qolganini ozod qiladi."""
        ...

    def release_deposit(self, *, reference: str, idempotency_key: str) -> ChargeResult:
        """Zalog blokini to'liq bekor qiladi."""
        ...

    def charge_rent(
        self, *, reference: str, amount: Decimal, idempotency_key: str
    ) -> ChargeResult:
        """Ijara summasini yechib oladi."""
        ...
