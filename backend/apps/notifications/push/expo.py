"""Expo Push provayderi — https://exp.host orqali (FCM/APNs abstraksiyasi).

Expo push xizmati Android (FCM) va iOS (APNs)ni yagona `ExponentPushToken[...]`
ostida birlashtiradi — bu bosqichda o'z FCM/APNs kalitlarimizni boshqarish
shart emas. Prod'da `PUSH_BACKEND` shunga o'rnatiladi.
"""
import httpx
from django.conf import settings

from .base import PushError, PushMessage, PushTokenInvalid

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"
_TIMEOUT = 10.0


class ExpoPushProvider:
    def send(self, message: PushMessage) -> str:
        payload = {
            "to": message.token,
            "title": message.title,
            "body": message.body,
            "sound": "default",
            "priority": "high",
            "channelId": "default",
            "data": message.data or {},
        }
        headers = {"accept": "application/json", "content-type": "application/json"}
        token = getattr(settings, "EXPO_ACCESS_TOKEN", "")
        if token:
            headers["authorization"] = f"Bearer {token}"

        try:
            resp = httpx.post(EXPO_PUSH_URL, json=payload, headers=headers, timeout=_TIMEOUT)
            resp.raise_for_status()
            body = resp.json()
        except httpx.HTTPError as exc:
            raise PushError(f"Expo push tarmoq xatosi: {exc}") from exc

        # Expo javobi: {"data": {"status": "ok"|"error", "id": "...", ...}}
        data = body.get("data") or {}
        status = data.get("status")
        if status == "ok":
            return data.get("id", "")
        details = data.get("details") or {}
        if details.get("error") == "DeviceNotRegistered":
            raise PushTokenInvalid(data.get("message", "DeviceNotRegistered"))
        raise PushError(f"Expo push rad etdi: {data.get('message') or status}")
