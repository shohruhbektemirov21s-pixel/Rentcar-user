"""MyID (KYC) provayder abstraksiyasi."""
from django.conf import settings
from django.utils.module_loading import import_string

from .base import KycProvider, KycResult

__all__ = ["KycProvider", "KycResult", "get_kyc_provider"]


def get_kyc_provider() -> KycProvider:
    return import_string(settings.KYC_BACKEND)()
