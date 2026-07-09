"""Mashina o'qish (read) so'rovlari — ayniqsa geo-qidiruv.

Yozish (write) mantiqidan ajratilgan: selektorlar faqat queryset qaytaradi.
"""
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.db.models import QuerySet

from .models import Car, CarStatus

MAX_RADIUS_KM = 50


def available_cars() -> QuerySet[Car]:
    return (
        Car.objects.filter(status=CarStatus.AVAILABLE)
        .select_related("owner")
        .prefetch_related("photos")
    )


def owner_cars(user_id) -> QuerySet[Car]:
    """Joriy foydalanuvchining barcha mashinalari (har qanday statusda)."""
    return (
        Car.objects.filter(owner_id=user_id)
        .select_related("owner")
        .prefetch_related("photos")
        .order_by("-created_at")
    )


def search_nearby(
    *,
    lat: float,
    lng: float,
    radius_km: float,
    brand: str | None = None,
    price_min: float | None = None,
    price_max: float | None = None,
) -> QuerySet[Car]:
    """Berilgan nuqta atrofidagi bo'sh mashinalar, masofa bo'yicha saralangan.

    PostGIS `ST_DWithin` (geography) ishlatiladi — radius metrlarda aniq.
    """
    radius_km = min(max(radius_km, 0), MAX_RADIUS_KM)
    point = Point(lng, lat, srid=4326)  # PostGIS tartibi: (x=lng, y=lat)

    qs = available_cars().filter(location__dwithin=(point, D(km=radius_km)))
    qs = qs.annotate(distance=Distance("location", point)).order_by("distance")

    if brand:
        qs = qs.filter(brand__iexact=brand)
    if price_min is not None:
        qs = qs.filter(price_per_day__gte=price_min)
    if price_max is not None:
        qs = qs.filter(price_per_day__lte=price_max)
    return qs
