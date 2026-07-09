"""Eskiz.uz SMS provayderi (real integratsiya skeleti).

Eskiz REST API: token oladi (email+parol), keyin SMS yuboradi.
API kaliti kelganda `send()` to'ldiriladi va sozlash env orqali:
    SMS_BACKEND=apps.notifications.sms.eskiz.EskizSmsProvider
    ESKIZ_EMAIL=... ESKIZ_PASSWORD=...
"""
import httpx
from django.conf import settings
from django.core.cache import cache

from .base import SmsError, SmsMessage

_TOKEN_CACHE_KEY = "eskiz:token"
_BASE_URL = "https://notify.eskiz.uz/api"


class EskizSmsProvider:
    def __init__(self) -> None:
        self.email = getattr(settings, "ESKIZ_EMAIL", None)
        self.password = getattr(settings, "ESKIZ_PASSWORD", None)
        if not (self.email and self.password):
            raise SmsError("ESKIZ_EMAIL / ESKIZ_PASSWORD sozlanmagan.")

    def _token(self) -> str:
        token = cache.get(_TOKEN_CACHE_KEY)
        if token:
            return token
        resp = httpx.post(
            f"{_BASE_URL}/auth/login",
            data={"email": self.email, "password": self.password},
            timeout=10,
        )
        if resp.status_code != 200:
            raise SmsError(f"Eskiz auth xatosi: {resp.status_code}")
        token = resp.json()["data"]["token"]
        cache.set(_TOKEN_CACHE_KEY, token, timeout=29 * 24 * 3600)  # token ~30 kun
        return token

    def send(self, message: SmsMessage) -> str:
        resp = httpx.post(
            f"{_BASE_URL}/message/sms/send",
            headers={"Authorization": f"Bearer {self._token()}"},
            data={"mobile_phone": message.phone.lstrip("+"), "message": message.text},
            timeout=10,
        )
        if resp.status_code not in (200, 201):
            raise SmsError(f"Eskiz yuborish xatosi: {resp.status_code} {resp.text}")
        return str(resp.json().get("id", ""))
