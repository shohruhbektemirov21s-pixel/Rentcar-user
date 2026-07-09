"""KYC biznes-mantiqi — MyID tekshiruvini boshqarish."""
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User

from .models import KycProfile, MyIdStatus
from .providers import get_kyc_provider


@transaction.atomic
def start_verification(user: User) -> KycProfile:
    """MyID tekshiruvini boshlaydi va natijani KycProfile'ga yozadi.

    Fake provayderda natija darhol keladi; real MyID'da bu async bo'lishi
    mumkin (u holda status PROCESSING qoldiriladi va webhook bilan yakunlanadi).
    """
    profile, _ = KycProfile.objects.select_for_update().get_or_create(user=user)

    if profile.myid_status == MyIdStatus.VERIFIED:
        return profile  # idempotent — qayta tekshirmaymiz

    profile.myid_status = MyIdStatus.PROCESSING
    profile.save(update_fields=["myid_status"])

    result = get_kyc_provider().verify(phone=user.phone, full_name=user.full_name)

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
