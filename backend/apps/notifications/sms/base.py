"""SMS provayder interfeysi (port)."""
from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class SmsMessage:
    phone: str
    text: str


class SmsError(Exception):
    """SMS yuborishda provayder xatosi."""


@runtime_checkable
class SmsProvider(Protocol):
    """Barcha SMS provayderlar (Eskiz, Play Mobile, Fake) shu interfeysga bo'ysunadi."""

    def send(self, message: SmsMessage) -> str:
        """SMS yuboradi va provayder xabar ID'sini qaytaradi. Xatoda SmsError."""
        ...
