"""Push provayder abstraksiyasi.

`get_push_provider()` `settings.PUSH_BACKEND` orqali kerakli implementatsiyani
qaytaradi: dev/test'da FakePushProvider, prod'da ExpoPushProvider.
"""
from django.conf import settings
from django.utils.module_loading import import_string

from .base import PushError, PushMessage, PushProvider, PushTokenInvalid

__all__ = [
    "PushError",
    "PushMessage",
    "PushProvider",
    "PushTokenInvalid",
    "get_push_provider",
]


def get_push_provider() -> PushProvider:
    return import_string(settings.PUSH_BACKEND)()
