"""Autentifikatsiya biznes-mantiqi (OTP orqali login).

View'lar yupqa qoladi — barcha qoidalar shu yerda, testlash oson.
"""
import hmac
import secrets
from datetime import timedelta
from hashlib import sha256

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.common.exceptions import DomainError
from apps.notifications.tasks import send_sms

from .models import OtpCode, User

OTP_TTL = timedelta(minutes=5)
OTP_LENGTH = 6


def _hash_code(phone: str, code: str) -> str:
    """Telefon + SECRET_KEY bilan HMAC — kodni qaytarib bo'lmaydigan hashga aylantiradi."""
    msg = f"{phone}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), msg, sha256).hexdigest()


class InvalidOtp(DomainError):
    status_code = 400
    default_code = "invalid_otp"
    default_detail = "Kod noto'g'ri yoki muddati o'tgan."


class OtpThrottled(DomainError):
    status_code = 429
    default_code = "otp_throttled"
    default_detail = "Kod so'rovlari juda tez-tez. Biroz kuting."


def _enforce_send_limits(phone: str) -> None:
    """Telefon RAQAMI bo'yicha cheklov (IP throttle yetarli emas — NAT + SMS-bombing).

    Ikki qatlam: resend cooldown (ketma-ket yuborishlar orasidagi minimal vaqt)
    va soatlik cap (bitta raqamga yuborilgan SMS soni).
    """
    cooldown = getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60)
    max_per_hour = getattr(settings, "OTP_MAX_PER_HOUR", 5)

    if cooldown and cache.get(f"otp:cooldown:{phone}"):
        raise OtpThrottled("Kod yaqinda yuborilgan. Biroz kutib, qayta urining.")
    if cache.get(f"otp:count:{phone}", 0) >= max_per_hour:
        raise OtpThrottled("Bu raqam uchun kod so'rovlari chegarasi tugadi. Keyinroq urining.")


def _mark_sent(phone: str) -> None:
    cooldown = getattr(settings, "OTP_RESEND_COOLDOWN_SECONDS", 60)
    if cooldown:
        cache.set(f"otp:cooldown:{phone}", 1, timeout=cooldown)
    count_key = f"otp:count:{phone}"
    cache.add(count_key, 0, timeout=3600)  # soatlik oyna (faqat bo'lmasa)
    try:
        cache.incr(count_key)
    except ValueError:  # oyna endigina tugagan bo'lsa
        cache.set(count_key, 1, timeout=3600)


def request_otp(phone: str) -> str | None:
    """Yangi OTP yaratadi, eskilarini bekor qiladi va SMS'ni navbatga qo'yadi.

    SMS yuborish DB tranzaksiyasidan TASHQARIDA, Celery orqali (A3) — so'rov
    yo'lida sekin gateway'ni kutmaydi. DEBUG rejimida kod qaytariladi (mobil
    dev uchun), aks holda None.
    """
    _enforce_send_limits(phone)

    # DB yozuvi — qisqa tranzaksiya (tarmoq I/O yo'q)
    with transaction.atomic():
        OtpCode.objects.filter(phone=phone, is_used=False).update(is_used=True)
        code = f"{secrets.randbelow(10**OTP_LENGTH):0{OTP_LENGTH}d}"
        OtpCode.objects.create(
            phone=phone,
            code_hash=_hash_code(phone, code),
            expires_at=timezone.now() + OTP_TTL,
        )

    # SMS enqueue — tranzaksiyadan tashqarida, non-blocking (A3)
    send_sms.delay(phone, f"RentCar tasdiqlash kodi: {code}")
    _mark_sent(phone)
    return code if settings.DEBUG else None


def verify_otp(phone: str, code: str) -> tuple[User, dict[str, str]]:
    """Kodni tekshiradi; to'g'ri bo'lsa foydalanuvchini yaratadi/topadi va JWT beradi.

    DIQQAT: xato-natija atomic blokdan CHIQQANDAN KEYIN raise qilinadi —
    aks holda `attempts += 1` ham rollback bo'lib, brute-force hisoblagichi
    hech qachon saqlanmasdi (butun funksiya atomic bo'lgan eski xato).
    """
    with transaction.atomic():
        otp = (
            OtpCode.objects.select_for_update()
            .filter(phone=phone, is_used=False, expires_at__gt=timezone.now())
            .order_by("-created_at")
            .first()
        )
        if otp is None:
            failure = "invalid"
        elif otp.attempts >= OtpCode.MAX_ATTEMPTS:
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            failure = "locked"
        elif not hmac.compare_digest(otp.code_hash, _hash_code(phone, code)):
            otp.attempts += 1
            otp.save(update_fields=["attempts"])
            failure = "invalid"
        else:
            failure = None
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            user, _ = User.objects.get_or_create(phone=phone)

    if failure == "locked":
        raise InvalidOtp("Urinishlar soni oshib ketdi. Yangi kod so'rang.")
    if failure:
        raise InvalidOtp

    return user, issue_tokens(user)


def issue_tokens(user: User) -> dict[str, str]:
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}
