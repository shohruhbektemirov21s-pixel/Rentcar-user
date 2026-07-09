"""MyID KYC provayderi (real integratsiya skeleti).

MyID OAuth2 client_credentials bilan token oladi, so'ng shaxs + prava
tekshiruvini so'raydi. Rasmiy shartnoma va endpoint'lar aniqlangач to'ldiriladi
(README §11.2). Sozlash:
    KYC_BACKEND=apps.kyc.providers.myid.MyIdProvider
    MYID_CLIENT_ID=... MYID_CLIENT_SECRET=...
"""
from django.conf import settings

from .base import KycError, KycResult


class MyIdProvider:
    def __init__(self) -> None:
        self.client_id = getattr(settings, "MYID_CLIENT_ID", None)
        self.client_secret = getattr(settings, "MYID_CLIENT_SECRET", None)
        if not (self.client_id and self.client_secret):
            raise KycError("MYID_CLIENT_ID / MYID_CLIENT_SECRET sozlanmagan.")

    def verify(self, *, phone: str, full_name: str = "") -> KycResult:
        # TODO(M1): rasmiy MyID API ulanganda amalga oshiriladi.
        #   1) POST /auth/token (client_credentials) -> access_token
        #   2) shaxs tekshiruvi (pasport) + haydovchilik guvohnomasi so'rovi
        #   3) natijani KycResult ga map qilish
        raise KycError("MyID integratsiyasi hali ulanmagan (shartnoma kutilmoqda).")
