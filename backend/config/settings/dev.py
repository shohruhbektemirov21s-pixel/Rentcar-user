"""Lokal ishlab chiqish sozlamalari."""
from .base import *  # noqa: F401,F403
from .base import env

DEBUG = True
ALLOWED_HOSTS = ["*"]

CORS_ALLOW_ALL_ORIGINS = True

# Dev'da Celery vazifalari sinxron ishlaydi (worker shart emas), agar env yoqmasa.
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)
