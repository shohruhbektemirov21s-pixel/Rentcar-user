from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.factories import UserFactory
from apps.bookings import services
from apps.bookings.models import BookingStatus
from apps.bookings.services import BookingConflict, InvalidTransition
from apps.cars.factories import CarFactory
from apps.cars.models import CarStatus
from apps.common.exceptions import DomainError
from apps.payments.models import DepositStatus, PaymentEvent, RentStatus

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def renter():
    return UserFactory(is_verified=True)  # KYC o'tgan


@pytest.fixture
def owner():
    return UserFactory(is_verified=True)


@pytest.fixture
def car(owner):
    return CarFactory(
        owner=owner, price_per_day=Decimal("100.00"), deposit_amount=Decimal("500.00")
    )


def _make(renter, car, days=2):
    return services.create_booking(
        renter=renter,
        car=car,
        start_date=TODAY,
        end_date=TODAY + timedelta(days=days - 1),
    )


class TestCreateBooking:
    def test_prices_and_deposit_snapshotted(self, renter, car):
        booking = _make(renter, car, days=3)
        assert booking.days == 3
        assert booking.total_price == Decimal("300.00")  # 3 * 100
        assert booking.deposit_amount == Decimal("500.00")
        assert booking.status == BookingStatus.PENDING
        assert booking.payment.deposit_status == DepositStatus.NONE

    def test_requires_kyc(self, car):
        unverified = UserFactory(is_verified=False)
        with pytest.raises(DomainError):
            _make(unverified, car)

    def test_blocks_unavailable_car(self, renter, car):
        car.status = CarStatus.MAINTENANCE
        car.save()
        with pytest.raises(BookingConflict):
            _make(renter, car)

    def test_overlap_rejected_after_confirm(self, renter, car, owner):
        b1 = _make(renter, car)
        services.confirm_booking(b1, by_user=owner)  # mashina band bo'ladi
        other = UserFactory(is_verified=True)
        with pytest.raises(BookingConflict):
            _make(other, car)

    def test_confirm_blocks_second_overlapping_pending(self, renter, car, owner):
        """Double-booking regressiyasi (Fix #1): ikkita PENDING booking bir xil
        sanalarga yaratilib, ikkinchisini confirm qilishga urinish bloklanadi
        va u uchun zalog bloklanmaydi."""
        other = UserFactory(is_verified=True)
        b1 = _make(renter, car)
        b2 = _make(other, car)  # PENDING mashinani band qilmaydi → yaratiladi
        services.confirm_booking(b1, by_user=owner)
        with pytest.raises(BookingConflict):
            services.confirm_booking(b2, by_user=owner)
        b2.refresh_from_db()
        assert b2.status == BookingStatus.PENDING
        # Ikkinchi ijarachi kartasidan zalog bloklanmagan.
        assert b2.payment.deposit_status == DepositStatus.NONE


class TestHappyPath:
    def test_full_flow_releases_deposit(self, renter, car, owner):
        booking = _make(renter, car)

        services.confirm_booking(booking, by_user=owner)
        booking.refresh_from_db()
        assert booking.status == BookingStatus.CONFIRMED
        assert booking.payment.deposit_status == DepositStatus.HELD
        booking.car.refresh_from_db()
        assert booking.car.status == CarStatus.RENTED

        services.start_booking(booking, by_user=owner)
        booking.refresh_from_db()
        assert booking.status == BookingStatus.ACTIVE

        services.return_booking(booking, by_user=owner)
        booking.refresh_from_db()
        assert booking.status == BookingStatus.COMPLETED
        assert booking.payment.deposit_status == DepositStatus.RELEASED
        assert booking.payment.deposit_captured == Decimal("0")
        booking.car.refresh_from_db()
        assert booking.car.status == CarStatus.AVAILABLE


class TestIncidentCapture:
    def test_incident_captures_deposit(self, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        services.start_booking(booking, by_user=owner)

        services.add_incident(booking, by_user=owner, type="damage", amount=Decimal("120.00"))
        services.return_booking(booking, by_user=owner)

        booking.refresh_from_db()
        assert booking.payment.deposit_status == DepositStatus.CAPTURED
        assert booking.payment.deposit_captured == Decimal("120.00")

    def test_deduction_capped_at_deposit(self, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        services.start_booking(booking, by_user=owner)
        # Zalog 500, zarar 900 → faqat 500 ushlanadi.
        services.add_incident(booking, by_user=owner, type="damage", amount=Decimal("900.00"))
        services.return_booking(booking, by_user=owner)

        booking.refresh_from_db()
        assert booking.payment.deposit_captured == Decimal("500.00")

    def test_incident_only_owner(self, renter, car):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=car.owner)
        services.start_booking(booking, by_user=car.owner)
        with pytest.raises(DomainError):
            services.add_incident(booking, by_user=renter, type="fine", amount=Decimal("10"))


class TestStateMachine:
    def test_cannot_start_before_confirm(self, renter, car, owner):
        booking = _make(renter, car)
        with pytest.raises(InvalidTransition):
            services.start_booking(booking, by_user=owner)

    def test_cannot_return_before_active(self, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        with pytest.raises(InvalidTransition):
            services.return_booking(booking, by_user=owner)

    def test_confirm_only_by_owner(self, renter, car):
        booking = _make(renter, car)
        with pytest.raises(DomainError):
            services.confirm_booking(booking, by_user=renter)

    def test_confirm_is_idempotent(self, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        # Ikkinchi confirm InvalidTransition beradi (holat endi CONFIRMED),
        # ammo hold faqat bir marta yozilgan.
        with pytest.raises(InvalidTransition):
            services.confirm_booking(booking, by_user=owner)
        assert PaymentEvent.objects.filter(kind="authorize").count() == 1


class TestCancel:
    def test_cancel_releases_held_deposit(self, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        services.cancel_booking(booking, by_user=renter)

        booking.refresh_from_db()
        assert booking.status == BookingStatus.CANCELLED
        assert booking.payment.deposit_status == DepositStatus.RELEASED
        booking.car.refresh_from_db()
        assert booking.car.status == CarStatus.AVAILABLE

    def test_rent_charge_idempotent(self, renter, car, owner):
        from apps.payments.services import charge_rent

        booking = _make(renter, car)
        charge_rent(booking.payment)
        charge_rent(booking.payment)  # ikkinchisi hech narsa qilmaydi
        booking.payment.refresh_from_db()
        assert booking.payment.rent_status == RentStatus.PAID
        assert PaymentEvent.objects.filter(kind="charge_rent").count() == 1


class TestBookingApi:
    def test_create_and_confirm_via_api(self, api_client, renter, car, owner):
        from rest_framework_simplejwt.tokens import RefreshToken

        def as_user(u):
            api_client.credentials(
                HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(u).access_token}"
            )

        as_user(renter)
        resp = api_client.post(
            "/api/bookings",
            {"car": str(car.id), "start_date": TODAY.isoformat(),
             "end_date": (TODAY + timedelta(days=1)).isoformat()},
        )
        assert resp.status_code == 201
        booking_id = resp.data["id"]

        as_user(owner)
        confirm = api_client.post(f"/api/bookings/{booking_id}/confirm")
        assert confirm.status_code == 200
        assert confirm.data["payment"]["deposit_status"] == DepositStatus.HELD

    def test_renter_cannot_confirm_via_api(self, auth_client, car):
        # auth_client.user boshqa (renter emas ega emas) → 404 (queryset'da yo'q)
        booking = _make(UserFactory(is_verified=True), car)
        resp = auth_client.post(f"/api/bookings/{booking.id}/confirm")
        assert resp.status_code == 404
