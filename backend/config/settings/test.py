"""Test (pytest / CI) sozlamalari."""
from .base import *  # noqa: F401,F403
from .base import REST_FRAMEWORK

DEBUG = False
ALLOWED_HOSTS = ["*"]

# Throttling'ni testlarda o'chiramiz (aniq throttle testi @override_settings bilan yoqadi).
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {"otp": None}}

# OTP telefon-cheklovi ham default o'chiq (aniq testlar @override_settings bilan yoqadi).
OTP_RESEND_COOLDOWN_SECONDS = 0
OTP_MAX_PER_HOUR = 10_000

# Testlarda tashqi Redis shart emas.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
CELERY_TASK_ALWAYS_EAGER = True
CHANNEL_LAYERS = {
    "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}
}

# Parol hashlashni tezlashtirish (test tezligi).
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
