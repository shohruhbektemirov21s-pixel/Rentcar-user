import io
from decimal import Decimal

import pytest
from django.contrib.gis.geos import Point
from django.urls import reverse
from PIL import Image

from apps.cars.factories import CarFactory
from apps.cars.models import Car, CarStatus

pytestmark = pytest.mark.django_db

# Toshkent markazi va undan ~2 km / ~40 km nuqtalar.
CENTER = {"lat": 41.2995, "lng": 69.2401}


def _image_file():
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), "red").save(buf, "JPEG")
    buf.seek(0)
    buf.name = "car.jpg"
    return buf


class TestDeposit:
    def test_manual_deposit_used_when_set(self):
        car = CarFactory.build(price_per_day=Decimal("100.00"), deposit_amount=Decimal("500.00"))
        assert car.effective_deposit == Decimal("500.00")

    def test_deposit_auto_computed_from_rate(self, settings):
        settings.DEPOSIT_DEFAULT_RATE = Decimal("0.30")
        car = CarFactory.build(price_per_day=Decimal("100.00"), deposit_amount=None)
        assert car.effective_deposit == Decimal("30.00")


class TestGeoSearch:
    def test_lists_available_cars(self, auth_client):
        CarFactory.create_batch(3)
        CarFactory(status=CarStatus.HIDDEN)
        resp = auth_client.get(reverse("cars:car-list"))
        assert resp.status_code == 200
        assert resp.data["count"] == 3  # yashirilgani chiqmaydi

    def test_nearby_orders_by_distance_and_respects_radius(self, auth_client):
        near = CarFactory(location=Point(69.2450, 41.3005, srid=4326))  # ~0.5 km
        far = CarFactory(location=Point(69.6000, 41.5000, srid=4326))  # ~40 km
        resp = auth_client.get(reverse("cars:car-list"), {**CENTER, "radius": 5})
        ids = [c["id"] for c in resp.data["results"]]
        assert str(near.id) in ids
        assert str(far.id) not in ids  # radiusdan tashqarida
        assert resp.data["results"][0]["distance_m"] is not None

    def test_price_filter(self, auth_client):
        CarFactory(price_per_day=Decimal("50"), location=Point(69.2401, 41.2995, srid=4326))
        CarFactory(price_per_day=Decimal("500"), location=Point(69.2401, 41.2995, srid=4326))
        resp = auth_client.get(reverse("cars:car-list"), {**CENTER, "radius": 5, "price_max": 100})
        assert resp.data["count"] == 1


class TestApiAccess:
    """Audit H1/H2 regressiyalari: anonim kirish yopiq, kontakt/hujjat sizmaydi."""

    def test_list_requires_auth(self, api_client):
        assert api_client.get(reverse("cars:car-list")).status_code == 401

    def test_mine_requires_auth(self, api_client):
        assert api_client.get("/api/cars/mine").status_code == 401

    def test_owner_phone_and_tech_passport_not_exposed(self, auth_client):
        CarFactory(tech_passport_no="AAF1234567")  # boshqa owner'ning mashinasi
        resp = auth_client.get(reverse("cars:car-list"))
        row = resp.data["results"][0]
        assert "phone" not in row["owner"]
        assert "tech_passport_no" not in row

    def test_owner_sees_own_tech_passport(self, auth_client):
        car = CarFactory(owner=auth_client.user, tech_passport_no="AAF1234567")
        resp = auth_client.get(reverse("cars:car-detail", args=[car.id]))
        assert resp.data["tech_passport_no"] == "AAF1234567"
        assert "phone" not in resp.data["owner"]


class TestCarCrud:
    def test_create_requires_auth(self, api_client):
        assert api_client.post(reverse("cars:car-list"), {}).status_code == 401

    def test_owner_set_from_request(self, auth_client):
        payload = {
            "brand": "Kia", "model": "K5", "year": 2023, "plate_number": "01A777AA",
            "price_per_day": "150.00", "lat": CENTER["lat"], "lng": CENTER["lng"],
        }
        resp = auth_client.post(reverse("cars:car-list"), payload)
        assert resp.status_code == 201
        car = Car.objects.get(id=resp.data["id"])
        assert car.owner_id == auth_client.user.id
        assert resp.data["latitude"] == pytest.approx(CENTER["lat"])

    def test_non_owner_cannot_update(self, auth_client):
        car = CarFactory()  # boshqa owner
        resp = auth_client.patch(
            reverse("cars:car-detail", args=[car.id]), {"price_per_day": "1"}
        )
        assert resp.status_code == 403

    def test_owner_can_upload_photo(self, auth_client):
        car = CarFactory(owner=auth_client.user)
        resp = auth_client.post(
            reverse("cars:car-photos", args=[car.id]),
            {"image": _image_file()},
            format="multipart",
        )
        assert resp.status_code == 201
        assert car.photos.count() == 1

    def test_photo_oversized_rejected(self, auth_client, settings):
        """Task: MEDIA_UPLOAD_MAX_MB dan katta rasm toza 400 bilan rad etiladi."""
        settings.MEDIA_UPLOAD_MAX_MB = 1
        car = CarFactory(owner=auth_client.user)
        big = _image_file()
        big.seek(0, io.SEEK_END)
        big.write(b"\0" * (1024 * 1024 + 1))  # JPEG oxiriga shovqin — hajm > 1 MB
        big.seek(0)
        resp = auth_client.post(
            reverse("cars:car-photos", args=[car.id]),
            {"image": big},
            format="multipart",
        )
        assert resp.status_code == 400
        assert car.photos.count() == 0

    def test_photo_wrong_extension_rejected(self, auth_client):
        """Faqat jpg/jpeg/png/webp qabul qilinadi — .gif rad etiladi."""
        car = CarFactory(owner=auth_client.user)
        bad = _image_file()
        bad.name = "car.gif"
        resp = auth_client.post(
            reverse("cars:car-photos", args=[car.id]),
            {"image": bad},
            format="multipart",
        )
        assert resp.status_code == 400
        assert car.photos.count() == 0

    def test_m7_fields_create_and_dto(self, auth_client):
        """M7.5 — km_limit / fuel_policy / tech_passport_no yoziladi va o'qiladi."""
        payload = {
            "brand": "Kia", "model": "Sonet", "year": 2024, "plate_number": "01A778AA",
            "price_per_day": "150.00", "lat": CENTER["lat"], "lng": CENTER["lng"],
            "km_limit_per_day": 200, "fuel_policy": "same_level",
            "tech_passport_no": "AAF1234567",
        }
        resp = auth_client.post(reverse("cars:car-list"), payload)
        assert resp.status_code == 201
        assert resp.data["km_limit_per_day"] == 200
        assert resp.data["fuel_policy"] == "same_level"
        assert resp.data["tech_passport_no"] == "AAF1234567"

    def test_m7_fields_defaults(self, auth_client):
        # Egasining o'zi so'raydi — aks holda tech_passport_no yashiriladi
        # (scraping himoyasi) va default'ni tekshirib bo'lmaydi.
        car = CarFactory(owner=auth_client.user)
        resp = auth_client.get(reverse("cars:car-detail", args=[car.id]))
        assert resp.data["km_limit_per_day"] is None  # null = cheksiz
        assert resp.data["fuel_policy"] == "full_to_full"
        assert resp.data["tech_passport_no"] == ""


class TestBlockedDatesApi:
    """M7.5 — band sanalar owner CRUD; begona → 404."""

    def _url(self, car):
        return f"/api/cars/{car.id}/blocked-dates"

    def test_owner_crud(self, auth_client):
        car = CarFactory(owner=auth_client.user)
        resp = auth_client.post(
            self._url(car),
            {"start_date": "2026-08-01", "end_date": "2026-08-05", "reason": "Ta'mir"},
        )
        assert resp.status_code == 201
        bd_id = resp.data["id"]

        listed = auth_client.get(self._url(car))
        assert listed.status_code == 200
        assert len(listed.data) == 1
        assert listed.data[0]["reason"] == "Ta'mir"

        deleted = auth_client.delete(f"{self._url(car)}/{bd_id}")
        assert deleted.status_code == 204
        assert auth_client.get(self._url(car)).data == []

    def test_invalid_range_400(self, auth_client):
        car = CarFactory(owner=auth_client.user)
        resp = auth_client.post(
            self._url(car), {"start_date": "2026-08-05", "end_date": "2026-08-01"}
        )
        assert resp.status_code == 400

    def test_stranger_404(self, auth_client):
        car = CarFactory()  # boshqa owner
        assert auth_client.get(self._url(car)).status_code == 404
        resp = auth_client.post(
            self._url(car), {"start_date": "2026-08-01", "end_date": "2026-08-02"}
        )
        assert resp.status_code == 404

    def test_delete_unknown_404(self, auth_client):
        car = CarFactory(owner=auth_client.user)
        resp = auth_client.delete(
            f"{self._url(car)}/00000000-0000-0000-0000-000000000000"
        )
        assert resp.status_code == 404
