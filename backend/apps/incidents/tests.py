"""Incidents testlari — yaratish oqimi (API), summa cheklovi va rasm validatorlari.

Zalogdan ushlab qolish (deduction) hisobining o'zi bookings testlarida
(TestIncidentCapture) qamrab olingan — bu yerda incident yuzasining o'zi:
API orqali yaratish, manfiy summa rad etilishi va IncidentPhoto model
validatorlari (hajm + kengaytma, apps.common.validators).
"""
import io
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.factories import UserFactory
from apps.bookings import services
from apps.cars.factories import CarFactory
from apps.incidents.models import Incident, IncidentPhoto, IncidentType

pytestmark = pytest.mark.django_db


@pytest.fixture
def renter():
    return UserFactory(is_verified=True)


@pytest.fixture
def owner():
    return UserFactory(is_verified=True)


@pytest.fixture
def car(owner):
    return CarFactory(
        owner=owner, price_per_day=Decimal("100.00"), deposit_amount=Decimal("500.00")
    )


@pytest.fixture
def active_booking(renter, car, owner):
    """Ijara ACTIVE holatga yetkaziladi — incident faqat shu holatda kiritiladi."""
    from datetime import timedelta

    from django.utils import timezone

    today = timezone.localdate()
    booking = services.create_booking(
        renter=renter, car=car, start_date=today, end_date=today + timedelta(days=1)
    )
    services.confirm_booking(booking, by_user=owner)
    services.start_booking(booking, by_user=owner)
    return booking


def _as(client, user):
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), "red").save(buf, "JPEG")
    return buf.getvalue()


class TestIncidentApi:
    def _url(self, booking):
        return reverse("bookings:booking-incident", args=[booking.id])

    def test_owner_creates_incident_via_api(self, api_client, active_booking, owner):
        resp = _as(api_client, owner).post(
            self._url(active_booking),
            {"type": "damage", "amount": "120.00", "description": "Bamper chizilgan"},
        )
        assert resp.status_code == 200
        incident = Incident.objects.get(booking=active_booking)
        assert incident.type == IncidentType.DAMAGE
        assert incident.amount == Decimal("120.00")
        assert incident.created_by == owner

    def test_negative_amount_rejected(self, api_client, active_booking, owner):
        resp = _as(api_client, owner).post(
            self._url(active_booking), {"type": "fine", "amount": "-10.00"}
        )
        assert resp.status_code == 400
        assert Incident.objects.count() == 0

    def test_renter_cannot_create_incident(self, api_client, active_booking, renter):
        resp = _as(api_client, renter).post(
            self._url(active_booking), {"type": "damage", "amount": "50.00"}
        )
        assert resp.status_code == 409  # DomainError → 409 Conflict
        assert Incident.objects.count() == 0


class TestIncidentPhotoValidators:
    """Task 2 — umumiy rasm validatorlari IncidentPhoto'da ham ishlaydi."""

    def _incident(self, active_booking, owner):
        return services.add_incident(
            active_booking, by_user=owner, type="damage", amount=Decimal("50.00")
        )

    def test_oversized_photo_rejected(self, settings, active_booking, owner):
        settings.MEDIA_UPLOAD_MAX_MB = 1
        incident = self._incident(active_booking, owner)
        big = SimpleUploadedFile(
            "dalil.jpg", _jpeg_bytes() + b"\0" * (1024 * 1024 + 1), "image/jpeg"
        )
        photo = IncidentPhoto(incident=incident, image=big)
        with pytest.raises(ValidationError) as exc:
            photo.full_clean()
        assert "image" in exc.value.error_dict

    def test_wrong_extension_rejected(self, active_booking, owner):
        incident = self._incident(active_booking, owner)
        bad = SimpleUploadedFile("dalil.gif", _jpeg_bytes(), "image/gif")
        photo = IncidentPhoto(incident=incident, image=bad)
        with pytest.raises(ValidationError) as exc:
            photo.full_clean()
        assert "image" in exc.value.error_dict
