"""Celery ilova ta'rifi.

Fon vazifalari: SMS yuborish, MyID tekshiruvi, to'lov holatini so'rash, push.
"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("rentcar")
# Barcha CELERY_ sozlamalarini Django settings'dan oladi.
app.config_from_object("django.conf:settings", namespace="CELERY")
# Har bir app ichidagi tasks.py avtomatik topiladi.
app.autodiscover_tasks()
