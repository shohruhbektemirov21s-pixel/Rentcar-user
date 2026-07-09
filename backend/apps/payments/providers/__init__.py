from django.conf import settings
from django.utils.module_loading import import_string

from .base import ChargeResult, PaymentError, PaymentProvider

__all__ = ["ChargeResult", "PaymentError", "PaymentProvider", "get_payment_provider"]


def get_payment_provider() -> PaymentProvider:
    return import_string(settings.PAYMENT_BACKEND)()
