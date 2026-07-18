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
        # Ijara haqi topshirish (start) paytida yechiladi — payout shu pulga tayanadi.
        assert booking.payment.rent_status == RentStatus.PAID

        services.return_booking(booking, by_user=owner)
        booking.refresh_from_db()
        assert booking.status == BookingStatus.COMPLETED
        assert booking.payment.deposit_status == DepositStatus.RELEASED
        assert booking.payment.deposit_captured == Decimal("0")
        booking.car.refresh_from_db()
        assert booking.car.status == CarStatus.AVAILABLE
        # return'dagi himoya-to'ri charge takror yechmagan (idempotent kalit).
        assert PaymentEvent.objects.filter(kind="charge_rent").count() == 1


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

    def test_cannot_start_before_start_date(self, renter, car, owner):
        """Owner CONFIRMED ijarani muddatidan haftalar oldin ACTIVE qilib,
        ijarachining bekor qilish huquqini yo'qota olmasligi kerak."""
        booking = services.create_booking(
            renter=renter,
            car=car,
            start_date=TODAY + timedelta(days=2),
            end_date=TODAY + timedelta(days=3),
        )
        services.confirm_booking(booking, by_user=owner)
        with pytest.raises(InvalidTransition):
            services.start_booking(booking, by_user=owner)
        booking.refresh_from_db()
        assert booking.status == BookingStatus.CONFIRMED
        assert booking.payment.rent_status == RentStatus.PENDING  # haq yechilmagan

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

    def test_cancel_pending_does_not_free_rented_car(self, renter, car, owner):
        """Regressiya: PENDING bekor qilinishi mashinani AVAILABLE qilmasligi kerak —
        aks holda parallel CONFIRMED ijaradagi mashina qayta listing'ga chiqadi."""
        other = UserFactory(is_verified=True)
        b1 = _make(renter, car)
        b2 = _make(other, car)  # ikkinchi PENDING so'rov
        services.confirm_booking(b1, by_user=owner)  # mashina RENTED

        services.cancel_booking(b2, by_user=other)

        b2.refresh_from_db()
        assert b2.status == BookingStatus.CANCELLED
        car.refresh_from_db()
        assert car.status == CarStatus.RENTED  # b1 hali band qilib turibdi

    def test_rent_charge_idempotent(self, renter, car, owner):
        from apps.payments.services import charge_rent

        booking = _make(renter, car)
        charge_rent(booking.payment)
        charge_rent(booking.payment)  # ikkinchisi hech narsa qilmaydi
        booking.payment.refresh_from_db()
        assert booking.payment.rent_status == RentStatus.PAID
        assert PaymentEvent.objects.filter(kind="charge_rent").count() == 1


class TestRentCharge:
    """Ijara haqi oqimga ulangan (audit H1): start'da yechiladi, return himoya to'ri."""

    def test_charge_failure_leaves_active_and_retryable(self, renter, car, owner):
        from apps.payments.providers import PaymentError
        from apps.payments.providers.fake import FakePaymentProvider

        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)

        FakePaymentProvider.fail_next = True
        with pytest.raises(PaymentError):
            services.start_booking(booking, by_user=owner)
        booking.refresh_from_db()
        # Intent yozildi (ACTIVE — endi cancel yo'q), lekin haq yechilmagan.
        assert booking.status == BookingStatus.ACTIVE
        assert booking.payment.rent_status == RentStatus.PENDING

        # Qayta chaqirish faqat charge'ni qayta uradi (retry yo'li).
        services.start_booking(booking, by_user=owner)
        booking.payment.refresh_from_db()
        assert booking.payment.rent_status == RentStatus.PAID

    def test_return_charges_rent_as_safety_net(self, renter, car, owner):
        from apps.payments.providers import PaymentError
        from apps.payments.providers.fake import FakePaymentProvider

        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        FakePaymentProvider.fail_next = True
        with pytest.raises(PaymentError):
            services.start_booking(booking, by_user=owner)

        # Owner retry qilmasdan to'g'ridan-to'g'ri qaytarsa ham haq yechiladi.
        services.return_booking(booking, by_user=owner)
        booking.refresh_from_db()
        assert booking.status == BookingStatus.COMPLETED
        assert booking.payment.rent_status == RentStatus.PAID


class TestBlockedDates:
    """M7.5 — owner band qilgan sanalar create/confirm'ni bloklashi."""

    def _block(self, car, start, end):
        from apps.cars.models import CarBlockedDate

        return CarBlockedDate.objects.create(car=car, start_date=start, end_date=end)

    def test_create_blocked_when_overlaps(self, renter, car):
        self._block(car, TODAY, TODAY + timedelta(days=2))
        with pytest.raises(BookingConflict):
            _make(renter, car, days=2)

    def test_create_ok_when_outside_blocked(self, renter, car):
        self._block(car, TODAY + timedelta(days=10), TODAY + timedelta(days=12))
        booking = _make(renter, car, days=2)  # kesishmaydi → o'tadi
        assert booking.status == BookingStatus.PENDING

    def test_confirm_blocked_when_owner_blocks_after_create(self, renter, car, owner):
        booking = _make(renter, car, days=2)
        # Owner PENDING paytida shu oraliqni band qilib qo'ydi.
        self._block(car, TODAY + timedelta(days=1), TODAY + timedelta(days=3))
        with pytest.raises(BookingConflict):
            services.confirm_booking(booking, by_user=owner)
        booking.refresh_from_db()
        assert booking.status == BookingStatus.PENDING
        assert booking.payment.deposit_status == DepositStatus.NONE  # zalog tegilmagan


class TestInspectionPhotos:
    """M7.2 — ko'rik rasmlari: faza-status mosligi va almashtirish semantikasi."""

    @staticmethod
    def _image(name="insp.jpg"):
        import io

        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (10, 10), "blue").save(buf, "JPEG")
        buf.seek(0)
        buf.name = name
        return buf

    def _url(self, booking):
        return f"/api/bookings/{booking.id}/inspection-photos"

    def _as(self, client, user):
        from rest_framework_simplejwt.tokens import RefreshToken

        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}"
        )
        return client

    def test_pre_requires_confirmed(self, api_client, renter, car, owner):
        booking = _make(renter, car)
        self._as(api_client, renter)
        # PENDING'da pre yuklab bo'lmaydi.
        resp = api_client.post(
            self._url(booking),
            {"phase": "pre", "slot": 1, "image": self._image()},
            format="multipart",
        )
        assert resp.status_code == 409

        services.confirm_booking(booking, by_user=owner)
        resp = api_client.post(
            self._url(booking),
            {"phase": "pre", "slot": 1, "image": self._image(), "odometer_km": 12345},
            format="multipart",
        )
        assert resp.status_code == 201
        assert resp.data["phase"] == "pre"
        assert resp.data["odometer_km"] == 12345

    def test_post_requires_active(self, api_client, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        self._as(api_client, owner)
        resp = api_client.post(
            self._url(booking),
            {"phase": "post", "slot": 2, "image": self._image()},
            format="multipart",
        )
        assert resp.status_code == 409  # hali CONFIRMED — post faqat ACTIVE'da

        services.start_booking(booking, by_user=owner)
        resp = api_client.post(
            self._url(booking),
            {"phase": "post", "slot": 2, "image": self._image()},
            format="multipart",
        )
        assert resp.status_code == 201

    def test_reupload_replaces_not_duplicates(self, api_client, renter, car, owner):
        from apps.bookings.models import InspectionPhoto

        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        self._as(api_client, renter)
        first = api_client.post(
            self._url(booking),
            {"phase": "pre", "slot": 3, "image": self._image("a.jpg")},
            format="multipart",
        )
        assert first.status_code == 201
        second = api_client.post(
            self._url(booking),
            {"phase": "pre", "slot": 3, "image": self._image("b.jpg")},
            format="multipart",
        )
        assert second.status_code == 200  # almashtirildi
        assert second.data["id"] == first.data["id"]
        assert InspectionPhoto.objects.filter(booking=booking).count() == 1

    def test_slot_out_of_range_400(self, api_client, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        self._as(api_client, renter)
        resp = api_client.post(
            self._url(booking),
            {"phase": "pre", "slot": 7, "image": self._image()},
            format="multipart",
        )
        assert resp.status_code == 400

    def test_stranger_cannot_upload_or_list(self, api_client, renter, car, owner):
        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        self._as(api_client, UserFactory(is_verified=True))
        resp = api_client.post(
            self._url(booking),
            {"phase": "pre", "slot": 1, "image": self._image()},
            format="multipart",
        )
        assert resp.status_code == 404  # begona → 404
        assert api_client.get(self._url(booking)).status_code == 404

    def test_participant_lists_photos(self, api_client, renter, car, owner):
        from django.core.files.base import ContentFile

        booking = _make(renter, car)
        services.confirm_booking(booking, by_user=owner)
        services.add_inspection_photo(
            booking,
            by_user=renter,
            phase="pre",
            slot=1,
            image=ContentFile(self._image().read(), name="x.jpg"),
        )
        self._as(api_client, owner)
        resp = api_client.get(self._url(booking))
        assert resp.status_code == 200
        assert len(resp.data) == 1
        assert resp.data[0]["image_url"]


class TestAutoCancelTask:
    """M7.6 — 24 soatda tasdiqlanmagan PENDING avtomatik bekor bo'ladi."""

    def _age(self, booking, hours):
        from apps.bookings.models import Booking

        Booking.objects.filter(pk=booking.pk).update(
            created_at=timezone.now() - timedelta(hours=hours)
        )

    def test_stale_pending_cancelled_with_push(
        self, renter, car, django_capture_on_commit_callbacks
    ):
        from apps.bookings.tasks import auto_cancel_stale_bookings
        from apps.notifications.push.fake import FakePushProvider
        from apps.notifications.services import register_token

        register_token(user=renter, token="ExponentPushToken[aaaaaaaaaaaaaaaaaaaaaa]")
        booking = _make(renter, car)
        self._age(booking, hours=25)

        with django_capture_on_commit_callbacks(execute=True):
            result = auto_cancel_stale_bookings()

        assert result == {"cancelled": 1}
        booking.refresh_from_db()
        assert booking.status == BookingStatus.CANCELLED
        assert booking.payment.deposit_status == DepositStatus.NONE  # hold yo'q edi
        assert len(FakePushProvider.outbox) == 1
        assert FakePushProvider.outbox[0].title == "Ijara bekor qilindi"
        assert FakePushProvider.outbox[0].data["booking"] == str(booking.id)

    def test_stale_pending_with_held_deposit_released(self, renter, car):
        # Confirm fazalari orasidagi crash: hold bajarilgan (HELD), booking esa
        # PENDING qolgan. Auto-cancel endi zalogni ham ozod qilishi shart —
        # aks holda bekor bookingda pul muzlab qolardi.
        from apps.bookings.tasks import auto_cancel_stale_bookings
        from apps.payments.services import hold_deposit

        booking = _make(renter, car)
        hold_deposit(booking.payment)
        self._age(booking, hours=25)

        result = auto_cancel_stale_bookings()

        assert result == {"cancelled": 1}
        booking.refresh_from_db()
        assert booking.status == BookingStatus.CANCELLED
        assert booking.payment.deposit_status == DepositStatus.RELEASED

    def test_fresh_pending_and_confirmed_untouched(self, renter, car, owner):
        from apps.bookings.tasks import auto_cancel_stale_bookings

        fresh = _make(renter, car)  # hozirgina yaratilgan PENDING

        other_car = CarFactory(owner=owner, price_per_day=Decimal("50.00"))
        confirmed = services.create_booking(
            renter=renter, car=other_car, start_date=TODAY, end_date=TODAY
        )
        services.confirm_booking(confirmed, by_user=owner)
        self._age(confirmed, hours=48)  # eski, lekin CONFIRMED — tegilmaydi

        result = auto_cancel_stale_bookings()
        assert result == {"cancelled": 0}
        fresh.refresh_from_db()
        confirmed.refresh_from_db()
        assert fresh.status == BookingStatus.PENDING
        assert confirmed.status == BookingStatus.CONFIRMED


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
