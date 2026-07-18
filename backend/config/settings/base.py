"""Umumiy (barcha muhitlar uchun) Django sozlamalari.

Muhitga xos sozlamalar dev.py / prod.py / test.py ichida override qilinadi.
Maxfiy qiymatlar faqat environment o'zgaruvchilaridan olinadi (12-factor).
"""
from datetime import timedelta
from pathlib import Path

import environ

# backend/config/settings/base.py -> backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, []),
    CORS_ALLOWED_ORIGINS=(list, []),
)

# Loyiha ildizidagi .env (agar mavjud bo'lsa) o'qiladi; CI/prod'da env real bo'ladi.
environ.Env.read_env(BASE_DIR / ".env")

# --- Asosiy ---------------------------------------------------------------
SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# --- Ilovalar -------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",  # PostGIS geo-qidiruv uchun (M2'da Car.location)
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",  # refresh token revoke (logout, rotatsiya)
    "rest_framework_gis",
    "corsheaders",
    "channels",  # WebSocket / real-time chat (M4)
]

LOCAL_APPS = [
    "apps.common",
    "apps.accounts",
    "apps.notifications",
    "apps.kyc",
    "apps.cars",
    "apps.bookings",
    "apps.payments",
    "apps.incidents",
    "apps.chat",  # M4 — real-time chat (Channels)
    "apps.disputes",  # M5 — zalog nizolari
    "apps.reviews",  # M7 — ikki tomonlama reyting
]

# `daphne` ASGI serverini runserver'ga ulash uchun ro'yxat boshida turishi shart.
INSTALLED_APPS = ["daphne"] + DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "apps.common.middleware.RequestIDMiddleware",  # har so'rovga correlation id (A4)
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --- Ma'lumotlar bazasi (PostGIS) ----------------------------------------
DATABASES = {
    "default": {
        **env.db("DATABASE_URL"),
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "CONN_MAX_AGE": env.int("DB_CONN_MAX_AGE", default=60),
    }
}

# --- Autentifikatsiya -----------------------------------------------------
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

# --- DRF ------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_PAGINATION_CLASS": "apps.common.pagination.DefaultPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "apps.common.exceptions.api_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "otp": "5/min",  # SMS OTP brute-force himoyasi (M1)
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_MINUTES", 30)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_DAYS", 30)),
    "ROTATE_REFRESH_TOKENS": True,
    # O'g'irlangan/eskirgan refresh token qayta ishlatilmasligi uchun rotatsiyada
    # eski token qora ro'yxatga tushadi (token_blacklist app kerak).
    "BLACKLIST_AFTER_ROTATION": True,
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# --- Redis / Cache / Celery / Channels ------------------------------------
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

CELERY_BROKER_URL = env("CELERY_BROKER_URL", default=REDIS_URL)
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default=REDIS_URL)
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=False)
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True

# Celery beat — davriy vazifalar. To'lov reconciliation (A2) PENDING saga
# yozuvlarini muntazam tekshiradi ("orphaned hold"ni topib tuzatadi).
PAYMENT_RECONCILE_STALE_SECONDS = env.int("PAYMENT_RECONCILE_STALE_SECONDS", default=120)
CELERY_BEAT_SCHEDULE = {
    "reconcile-pending-payments": {
        "task": "apps.payments.tasks.reconcile_pending_payments",
        "schedule": env.int("PAYMENT_RECONCILE_INTERVAL", default=300),  # har 5 daqiqa
    },
    # M7.6 — owner tasdiqlamagan eski PENDING ijaralarni avtomatik bekor qilish.
    "auto-cancel-stale-bookings": {
        "task": "apps.bookings.tasks.auto_cancel_stale_bookings",
        "schedule": env.int("BOOKING_AUTO_CANCEL_INTERVAL", default=3600),  # har soat
    },
}

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [REDIS_URL]},
    }
}

# --- Fayl saqlash (S3 / MinIO) --------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Media yuklash cheklovi: bitta rasm shu MB'dan oshmasin (apps.common.validators).
MEDIA_UPLOAD_MAX_MB = env.int("MEDIA_UPLOAD_MAX_MB", default=5)
# Django'ning umumiy so'rov-tanasi cheklovi ham rasm limitiga mos bo'lsin.
DATA_UPLOAD_MAX_MEMORY_SIZE = MEDIA_UPLOAD_MAX_MB * 1024 * 1024

# --- Tashqi provayder adapterlari (M1–M3) ---------------------------------
# Har bir integratsiya settings orqali almashadi: dev'da Fake, prod'da real.
SMS_BACKEND = env("SMS_BACKEND", default="apps.notifications.sms.fake.FakeSmsProvider")
KYC_BACKEND = env("KYC_BACKEND", default="apps.kyc.providers.fake.FakeKycProvider")
PAYMENT_BACKEND = env(
    "PAYMENT_BACKEND", default="apps.payments.providers.fake.FakePaymentProvider"
)
PUSH_BACKEND = env(
    "PUSH_BACKEND", default="apps.notifications.push.fake.FakePushProvider"
)
# Expo push xizmati ("enhanced security" yoqilgan bo'lsa) Bearer token talab qiladi.
EXPO_ACCESS_TOKEN = env("EXPO_ACCESS_TOKEN", default="")

# --- Biznes qoidalari -----------------------------------------------------
# Zalog owner tomonidan qo'lda kiritilmasa, kunlik narxning shu ulushidan
# avtomatik hisoblanadi (README §11.3 — "ikkisi ham" siyosati).
from decimal import Decimal  # noqa: E402

DEPOSIT_DEFAULT_RATE = Decimal(env("DEPOSIT_DEFAULT_RATE", default="0.30"))

# Platforma komissiyasi — owner payout'idan ushlanadigan ulush (M7.3).
PLATFORM_COMMISSION_RATE = Decimal(env("PLATFORM_COMMISSION_RATE", default="0.15"))

# PENDING ijara shu soatdan keyin ham tasdiqlanmasa avtomatik bekor bo'ladi (M7.6).
BOOKING_AUTO_CANCEL_HOURS = env.int("BOOKING_AUTO_CANCEL_HOURS", default=24)

# OTP (SMS kod) — telefon RAQAMI bo'yicha cheklov (IP throttle'dan tashqari).
OTP_RESEND_COOLDOWN_SECONDS = env.int("OTP_RESEND_COOLDOWN_SECONDS", default=60)
OTP_MAX_PER_HOUR = env.int("OTP_MAX_PER_HOUR", default=5)

# --- Til / vaqt -----------------------------------------------------------
LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

# --- Logging (structured + request correlation, A4) -----------------------
# LOG_FORMAT=json → prod'da log yig'gichlar (Loki/ELK) uchun; aks holda o'qishga
# qulay matn. Har yozuvda `request_id` bo'ladi (RequestIDMiddleware qo'yadi).
LOG_FORMAT = env("LOG_FORMAT", default="plain")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "apps.common.middleware.RequestIDLogFilter"},
    },
    "formatters": {
        "plain": {
            "format": "%(asctime)s %(levelname)s [%(request_id)s] %(name)s %(message)s",
        },
        "json": {
            "()": "apps.common.middleware.JSONLogFormatter",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": LOG_FORMAT if LOG_FORMAT in ("plain", "json") else "plain",
            "filters": ["request_id"],
        },
    },
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
