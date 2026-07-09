"""Soxta SMS provayder — dev va testlar uchun.

Haqiqiy SMS yubormaydi; xabarni logga yozadi va xotirada saqlaydi
(testlarda `FakeSmsProvider.outbox` orqali tekshirish mumkin).
"""
import logging

from .base import SmsMessage

logger = logging.getLogger("apps.notifications.sms")


class FakeSmsProvider:
    # Jarayon ichida umumiy — testlar oxirgi yuborilgan kodni ko'ra oladi.
    outbox: list[SmsMessage] = []

    def send(self, message: SmsMessage) -> str:
        self.outbox.append(message)
        logger.info("[FAKE SMS] %s -> %s", message.phone, message.text)
        return f"fake-{len(self.outbox)}"
