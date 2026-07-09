"""SMS provayder abstraksiyasi.

`get_sms_provider()` settings.SMS_BACKEND orqali kerakli implementatsiyani
qaytaradi: dev/test'da FakeSmsProvider, prod'da EskizSmsProvider.
"""
from django.conf import settings
from django.utils.module_loading import import_string

from .base import SmsMessage, SmsProvider

__all__ = ["SmsMessage", "SmsProvider", "get_sms_provider"]


def get_sms_provider() -> SmsProvider:
    return import_string(settings.SMS_BACKEND)()
