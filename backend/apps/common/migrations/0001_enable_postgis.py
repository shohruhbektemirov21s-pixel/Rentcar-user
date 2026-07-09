"""PostGIS extension'ni yoqadi.

Bu birinchi migratsiya bo'lishi kerak — geo maydonlarga (Car.location) ega
boshqa migratsiyalar bundan oldin ishlay olmaydi. Test bazasi har safar
noldan yaratilgani uchun bu yerda yoqiladi.
"""
from django.contrib.postgres.operations import CreateExtension
from django.db import migrations


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        CreateExtension("postgis"),
    ]
