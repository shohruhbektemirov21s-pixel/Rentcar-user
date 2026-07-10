"""Bildirishnoma biznes-mantiqi — token boshqaruvi va push tarqatish.

`notify_user()` — domen kodidan chaqiriladigan yagona kirish nuqtasi: bir
foydalanuvchining barcha faol tokenlariga push'ni Celery orqali navbatga qo'yadi
(so'rov/tranzaksiya yo'lini bloklamaydi). Tranzaksiya ichidan chaqirilsa
`transaction.on_commit` bilan — rollback bo'lsa yolg'on bildirishnoma ketmaydi.
"""
from django.db import transaction

from .models import Platform, PushToken


def register_token(*, user, token: str, platform: str = Platform.ANDROID) -> PushToken:
    """Push tokenni ro'yxatga oladi (idempotent, egani ko'chirish bilan).

    Token unique — bir qurilma boshqa hisobga o'tsa, yozuv o'sha qurilma uchun
    yangi egaga biriktiriladi (yangi user ilgarigi userning push'larini olmasin).
    """
    obj, _ = PushToken.objects.update_or_create(
        token=token,
        defaults={"user": user, "platform": platform, "is_active": True},
    )
    return obj


def deactivate_token(*, token: str) -> int:
    """Tokenni o'chiradi (logout yoki `DeviceNotRegistered`). Idempotent."""
    return PushToken.objects.filter(token=token, is_active=True).update(is_active=False)


def notify_user(user_id, *, title: str, body: str, data: dict | None = None) -> None:
    """Foydalanuvchining faol qurilmalariga push'ni navbatga qo'yadi.

    Import task ichida — Celery/Django yuklanish tsiklidagi aylanma importdan
    qochish uchun. Enqueue qilish arzon; haqiqiy yuborish worker'da.
    """
    from .tasks import send_push

    def _enqueue() -> None:
        tokens = PushToken.objects.filter(user_id=user_id, is_active=True).values_list(
            "token", flat=True
        )
        for token in tokens:
            send_push.delay(token, title, body, data or {})

    # Ochiq tranzaksiya bo'lsa — faqat commit'dan keyin (rollback'da push ketmaydi).
    transaction.on_commit(_enqueue)
