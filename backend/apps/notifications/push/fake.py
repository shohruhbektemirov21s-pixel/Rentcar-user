"""Soxta push provayder — dev va testlar uchun.

Haqiqiy push yubormaydi; xabarni logga yozadi va xotirada saqlaydi
(testlarda `FakePushProvider.outbox` orqali tekshirish mumkin).
"""
import logging

from .base import PushMessage, PushTokenInvalid

logger = logging.getLogger("apps.notifications.push")


class FakePushProvider:
    # Jarayon ichida umumiy — testlar yuborilgan push'larni ko'ra oladi.
    outbox: list[PushMessage] = []

    def send(self, message: PushMessage) -> str:
        # Testlar token yaroqsizligi yo'lini ham tekshira olishi uchun
        # maxsus sehrli token: yuborishda `PushTokenInvalid`.
        if message.token == "ExponentPushToken[invalid]":
            raise PushTokenInvalid("DeviceNotRegistered")
        self.outbox.append(message)
        logger.info("[FAKE PUSH] %s -> %s / %s", message.token, message.title, message.body)
        return f"fake-{len(self.outbox)}"
