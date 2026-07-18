"""KYC biznes-mantiqi — MyID tekshiruvini boshqarish."""
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User

from .models import KycProfile, MyIdStatus
from .providers import get_kyc_provider


def start_verification(user: User) -> KycProfile:
    """MyID tekshiruvini boshlaydi va natijani KycProfile'ga yozadi.

    Fake provayderda natija darhol keladi; real MyID'da bu async bo'lishi
    mumkin (u holda status PROCESSING qoldiriladi va webhook bilan yakunlanadi).

    Tashqi provayder chaqiruvi DB-lock ichida bo'lmasligi uchun uch fazaga
    bo'lingan (A1 — payments.services bilan bir xil naqsh): sekin/timeout'ga
    ketgan verify KycProfile qatorini va connection'ni band qilib turmaydi.
    """
    # Faza 1: qisqa lock — idempotentlik + PROCESSING intent (tashqi chaqiruv YO'Q)
    with transaction.atomic():
        profile, _ = KycProfile.objects.select_for_update().get_or_create(user=user)
        if profile.myid_status == MyIdStatus.VERIFIED:
            return profile  # idempotent — qayta tekshirmaymiz
        profile.myid_status = MyIdStatus.PROCESSING
        profile.save(update_fields=["myid_status"])

    # Faza 2: tashqi chaqiruv — HECH QANDAY lock ushlanmaydi
    result = get_kyc_provider().verify(phone=user.phone, full_name=user.full_name)

    # Faza 3: qisqa lock — natijani yozish (parallel VERIFIED qayta yozilmaydi)
    with transaction.atomic():
        profile = KycProfile.objects.select_for_update().get(pk=profile.pk)
        if profile.myid_status == MyIdStatus.VERIFIED:
            return profile

        if not (result.verified and result.license_verified):
            profile.myid_status = MyIdStatus.REJECTED
            profile.license_verified = False
            profile.save(update_fields=["myid_status", "license_verified"])
            return profile

        profile.passport_no = result.passport_no
        profile.license_no = result.license_no
        profile.license_verified = True
        profile.myid_status = MyIdStatus.VERIFIED
        profile.verified_at = timezone.now()
        profile.save()

        # Ijara olish sharti: pasport + prava tasdiqlangan.
        User.objects.filter(pk=user.pk).update(is_verified=True)
    user.is_verified = True
    return profile
