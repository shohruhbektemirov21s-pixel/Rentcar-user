"""Push provayder interfeysi (port) — SMS abstraksiyasi bilan bir xil naqsh."""
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class PushMessage:
    token: str
    title: str
    body: str
    # Klient deep-link/navigatsiya uchun ixtiyoriy yuk (masalan {"type":"chat","room":"..."}).
    data: dict = field(default_factory=dict)


class PushError(Exception):
    """Push yuborishda vaqtinchalik provayder xatosi (retry qilinadi)."""


class PushTokenInvalid(PushError):
    """Token yaroqsiz (`DeviceNotRegistered`) — retry emas, token o'chiriladi."""


@runtime_checkable
class PushProvider(Protocol):
    """Barcha push provayderlar (Expo, Fake) shu interfeysga bo'ysunadi."""

    def send(self, message: PushMessage) -> str:
        """Bitta push yuboradi; provayder xabar ID'sini qaytaradi.

        Vaqtinchalik xatoda `PushError`, token yaroqsizligida `PushTokenInvalid`.
        """
        ...
