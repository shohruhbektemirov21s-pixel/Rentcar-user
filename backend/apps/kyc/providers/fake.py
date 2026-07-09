"""Soxta KYC provayder — dev/testlar uchun.

Har doim muvaffaqiyatli, pravasi bor natija qaytaradi. Testlarda rad etilgan
holatni sinash uchun `FakeKycProvider.next_result` ni override qilish mumkin.
"""
from .base import KycResult


class FakeKycProvider:
    next_result: KycResult | None = None

    def verify(self, *, phone: str, full_name: str = "") -> KycResult:
        if self.next_result is not None:
            return self.next_result
        # Telefon oxirgi 7 raqamidan barqaror soxta hujjat raqamlari.
        tail = phone.lstrip("+")[-7:]
        return KycResult(
            verified=True,
            passport_no=f"AA{tail}",
            license_no=f"DL{tail}",
            license_verified=True,
        )
