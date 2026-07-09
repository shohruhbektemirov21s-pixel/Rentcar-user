"""KYC provayder interfeysi (port)."""
from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class KycResult:
    """MyID tekshiruvi natijasi."""

    verified: bool
    passport_no: str
    license_no: str
    license_verified: bool


class KycError(Exception):
    """KYC provayderi bilan ishlashda xato."""


@runtime_checkable
class KycProvider(Protocol):
    def verify(self, *, phone: str, full_name: str = "") -> KycResult:
        """Foydalanuvchi shaxsi va pravasini tekshiradi. Xatoda KycError."""
        ...
