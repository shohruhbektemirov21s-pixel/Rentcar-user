import re

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import OtpCode, Role, User
from apps.notifications.sms.fake import FakeSmsProvider

pytestmark = pytest.mark.django_db


def _sent_code() -> str:
    """Oxirgi yuborilgan soxta SMS matnidan OTP kodni ajratadi."""
    text = FakeSmsProvider.outbox[-1].text
    return re.search(r"\d{6}", text).group()


class TestUserModel:
    def test_create_user_defaults_to_renter_without_password(self):
        user = User.objects.create_user(phone="+998901112233")
        assert user.role == Role.RENTER
        assert user.has_usable_password() is False
        assert user.can_rent is False

    def test_create_superuser(self):
        admin = User.objects.create_superuser(phone="+998900000000", password="x")
        assert admin.is_staff and admin.is_superuser
        assert admin.role == Role.ADMIN

    def test_phone_is_required(self):
        with pytest.raises(ValueError, match="Telefon"):
            User.objects.create_user(phone="")

    def test_can_rent_requires_verification(self, user):
        assert user.can_rent is False
        user.is_verified = True
        assert user.can_rent is True


class TestOtpFlow:
    def test_request_otp_sends_sms_and_creates_code(self, api_client):
        resp = api_client.post(reverse("accounts:request-otp"), {"phone": "+998901112233"})
        assert resp.status_code == 200
        assert len(FakeSmsProvider.outbox) == 1
        assert OtpCode.objects.filter(phone="+998901112233", is_used=False).count() == 1

    def test_invalid_phone_rejected(self, api_client):
        resp = api_client.post(reverse("accounts:request-otp"), {"phone": "12345"})
        assert resp.status_code == 400

    def test_verify_otp_creates_user_and_returns_tokens(self, api_client):
        phone = "+998901112233"
        api_client.post(reverse("accounts:request-otp"), {"phone": phone})
        resp = api_client.post(
            reverse("accounts:verify-otp"), {"phone": phone, "code": _sent_code()}
        )
        assert resp.status_code == 200
        assert "access" in resp.data and "refresh" in resp.data
        assert resp.data["user"]["phone"] == phone
        assert User.objects.filter(phone=phone).exists()

    def test_second_request_invalidates_first_code(self, api_client):
        phone = "+998901112233"
        api_client.post(reverse("accounts:request-otp"), {"phone": phone})
        first = _sent_code()
        api_client.post(reverse("accounts:request-otp"), {"phone": phone})
        resp = api_client.post(reverse("accounts:verify-otp"), {"phone": phone, "code": first})
        assert resp.status_code == 400  # eski kod bekor qilingan

    def test_wrong_code_fails(self, api_client):
        phone = "+998901112233"
        api_client.post(reverse("accounts:request-otp"), {"phone": phone})
        wrong = "000000" if _sent_code() != "000000" else "111111"
        resp = api_client.post(reverse("accounts:verify-otp"), {"phone": phone, "code": wrong})
        assert resp.status_code == 400

    def test_expired_code_fails(self, api_client):
        phone = "+998901112233"
        api_client.post(reverse("accounts:request-otp"), {"phone": phone})
        code = _sent_code()
        OtpCode.objects.filter(phone=phone).update(
            expires_at=timezone.now() - timezone.timedelta(minutes=1)
        )
        resp = api_client.post(reverse("accounts:verify-otp"), {"phone": phone, "code": code})
        assert resp.status_code == 400

    def test_max_attempts_locks_code(self, api_client):
        phone = "+998901112233"
        api_client.post(reverse("accounts:request-otp"), {"phone": phone})
        for _ in range(OtpCode.MAX_ATTEMPTS):
            api_client.post(reverse("accounts:verify-otp"), {"phone": phone, "code": "999999"})
        # Endi to'g'ri kod ham ishlamaydi.
        resp = api_client.post(
            reverse("accounts:verify-otp"), {"phone": phone, "code": _sent_code()}
        )
        assert resp.status_code == 400

    def test_rate_limit_enforced(self, api_client, monkeypatch):
        # override_settings(REST_FRAMEWORK=...) bu yerda ishlamaydi:
        # SimpleRateThrottle.THROTTLE_RATES sinf atributi import paytidagi
        # dict'ga bog'langan, DRF reload esa YANGI dict yaratadi — shu bois
        # mavjud dict'ning o'zini vaqtincha yangilaymiz.
        from rest_framework.throttling import SimpleRateThrottle

        monkeypatch.setitem(SimpleRateThrottle.THROTTLE_RATES, "otp", "2/min")
        cache.clear()
        for _ in range(2):
            api_client.post(reverse("accounts:request-otp"), {"phone": "+998901112233"})
        resp = api_client.post(reverse("accounts:request-otp"), {"phone": "+998901112233"})
        assert resp.status_code == 429


class TestOtpPhoneLimits:
    """Telefon RAQAMI bo'yicha cheklov (IP throttle'dan mustaqil, Fix #4)."""

    PHONE = "+998901112233"

    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=60, OTP_MAX_PER_HOUR=100)
    def test_resend_cooldown_blocks_rapid_repeat(self, api_client):
        cache.clear()
        first = api_client.post(reverse("accounts:request-otp"), {"phone": self.PHONE})
        assert first.status_code == 200
        again = api_client.post(reverse("accounts:request-otp"), {"phone": self.PHONE})
        assert again.status_code == 429  # cooldown ichida
        assert again.data["error"]["code"] == "otp_throttled"

    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=0, OTP_MAX_PER_HOUR=2)
    def test_hourly_cap_blocks_after_limit(self, api_client):
        cache.clear()
        for _ in range(2):
            ok = api_client.post(reverse("accounts:request-otp"), {"phone": self.PHONE})
            assert ok.status_code == 200
        capped = api_client.post(reverse("accounts:request-otp"), {"phone": self.PHONE})
        assert capped.status_code == 429

    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=60, OTP_MAX_PER_HOUR=100)
    def test_cooldown_is_per_phone(self, api_client):
        cache.clear()
        api_client.post(reverse("accounts:request-otp"), {"phone": self.PHONE})
        # Boshqa raqam cooldown'dan mustaqil.
        other = api_client.post(reverse("accounts:request-otp"), {"phone": "+998900000001"})
        assert other.status_code == 200


class TestLogout:
    def test_logout_blacklists_refresh_token(self, auth_client, user):
        refresh = str(RefreshToken.for_user(user))
        resp = auth_client.post(reverse("accounts:logout"), {"refresh": refresh})
        assert resp.status_code == 205
        # Qora ro'yxatga tushgan refresh endi yangi access bera olmaydi.
        again = auth_client.post(reverse("accounts:token-refresh"), {"refresh": refresh})
        assert again.status_code == 401

    def test_logout_requires_refresh(self, auth_client):
        resp = auth_client.post(reverse("accounts:logout"), {})
        assert resp.status_code == 400


class TestMeEndpoint:
    def test_requires_auth(self, api_client):
        assert api_client.get(reverse("accounts:me")).status_code == 401

    def test_returns_current_user(self, auth_client):
        resp = auth_client.get(reverse("accounts:me"))
        assert resp.status_code == 200
        assert resp.data["phone"] == auth_client.user.phone

    def test_can_update_full_name(self, auth_client):
        resp = auth_client.patch(reverse("accounts:me"), {"full_name": "Ali Valiyev"})
        assert resp.status_code == 200
        assert resp.data["full_name"] == "Ali Valiyev"

    def test_cannot_change_role(self, auth_client):
        auth_client.patch(reverse("accounts:me"), {"role": "admin"})
        auth_client.user.refresh_from_db()
        assert auth_client.user.role == Role.RENTER
