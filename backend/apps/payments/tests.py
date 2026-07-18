"""To'lov saga/idempotentlik testlari (Fix #2, #3).

DB-li testlar CI'da ishlaydi (PostGIS kerak). Amal bo'yicha idempotentlik
kaliti, saga PENDING→CONFIRMED oqimi, provayder xatosi va reconciliation
(orphaned hold'ni tuzatish) qamrab olingan.
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.factories import UserFactory
from apps.bookings import services as booking_services
from apps.cars.factories import CarFactory
from apps.payments.models import DepositStatus, EventStatus, PaymentEvent, RentStatus
from apps.payments.providers import PaymentError
from apps.payments.providers.fake import FakePaymentProvider
from apps.payments.services import charge_rent, hold_deposit
from apps.payments.tasks import reconcile_pending_payments

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def payment():
    renter = UserFactory(is_verified=True)
    owner = UserFactory(is_verified=True)
    car = CarFactory(owner=owner, price_per_day=Decimal("100.00"), deposit_amount=Decimal("500.00"))
    booking = booking_services.create_booking(
        renter=renter, car=car, start_date=TODAY, end_date=TODAY + timedelta(days=1)
    )
    return booking.payment


def _backdate(payment, seconds=600):
    PaymentEvent.objects.filter(payment=payment).update(
        created_at=timezone.now() - timedelta(seconds=seconds)
    )


class TestIdempotencyKeys:
    def test_hold_uses_operation_scoped_key(self, payment):
        hold_deposit(payment)
        key = f"hold:{payment.booking_id}"
        assert ("hold", key) in FakePaymentProvider.calls
        event = PaymentEvent.objects.get(kind="authorize")
        assert event.idempotency_key == key
        assert event.status == EventStatus.CONFIRMED

    def test_distinct_keys_per_operation(self, payment):
        hold_deposit(payment)
        charge_rent(payment)
        keys = {k for _, k in FakePaymentProvider.calls}
        assert f"hold:{payment.booking_id}" in keys
        assert f"rent:{payment.booking_id}" in keys  # boshqa amal — boshqa kalit

    def test_hold_is_idempotent_single_event(self, payment):
        hold_deposit(payment)
        hold_deposit(payment)  # ikkinchisi fast-path'da qaytadi
        assert PaymentEvent.objects.filter(kind="authorize").count() == 1


class TestSagaFailure:
    def test_provider_error_marks_event_failed(self, payment):
        FakePaymentProvider.fail_next = True
        with pytest.raises(PaymentError):
            hold_deposit(payment)
        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.NONE  # pul bloklanmadi
        event = PaymentEvent.objects.get(kind="authorize")
        assert event.status == EventStatus.FAILED


class TestReconciliation:
    def test_confirms_stuck_pending_when_db_reflects(self, payment):
        # Hold bajarildi (HELD), lekin event confirm crash'idan PENDING qoldi.
        hold_deposit(payment)
        PaymentEvent.objects.filter(payment=payment, kind="authorize").update(
            status=EventStatus.PENDING
        )
        _backdate(payment)

        reconcile_pending_payments.delay()

        event = PaymentEvent.objects.get(kind="authorize")
        assert event.status == EventStatus.CONFIRMED

    def test_redrives_orphaned_hold(self, payment):
        # Provayder authorize muvaffaqiyatli, lekin DB yangilanmadi (orphaned hold):
        # PENDING event bor, deposit hali NONE.
        PaymentEvent.objects.create(
            payment=payment,
            kind="authorize",
            status=EventStatus.PENDING,
            idempotency_key=f"hold:{payment.booking_id}",
            amount=payment.deposit_amount,
        )
        _backdate(payment)

        reconcile_pending_payments.delay()

        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.HELD
        event = PaymentEvent.objects.get(kind="authorize")
        assert event.status == EventStatus.CONFIRMED

    def test_fresh_pending_not_touched(self, payment):
        # Endigina yaratilgan PENDING (stale emas) — reconcile tegmaydi.
        PaymentEvent.objects.create(
            payment=payment,
            kind="charge_rent",
            status=EventStatus.PENDING,
            idempotency_key=f"rent:{payment.booking_id}",
            amount=payment.rent_amount,
        )
        reconcile_pending_payments.delay()
        payment.refresh_from_db()
        assert payment.rent_status == RentStatus.PENDING  # o'zgarmadi

    def _cancel(self, payment):
        from apps.bookings.models import Booking, BookingStatus

        Booking.objects.filter(pk=payment.booking_id).update(status=BookingStatus.CANCELLED)

    def test_orphaned_hold_on_cancelled_booking_released(self, payment):
        # Crash-stsenariy: hold intent PENDING qoldi, booking esa keyin bekor
        # qilindi (cancel deposit=NONE ko'rgani uchun release qilmagan).
        # Reconcile hold'ni HELD qilib qo'yishi EMAS, ozod qilishi shart.
        PaymentEvent.objects.create(
            payment=payment,
            kind="authorize",
            status=EventStatus.PENDING,
            idempotency_key=f"hold:{payment.booking_id}",
            amount=payment.deposit_amount,
        )
        self._cancel(payment)
        _backdate(payment)

        reconcile_pending_payments.delay()

        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.RELEASED  # muzlab qolmadi
        event = PaymentEvent.objects.get(kind="authorize")
        assert event.status == EventStatus.CONFIRMED
        release = PaymentEvent.objects.get(kind="release")
        assert release.status == EventStatus.CONFIRMED

    def test_held_deposit_on_cancelled_booking_swept(self, payment):
        # Boshqa yo'l: hold to'liq bajarilgan (HELD), lekin cancel'dagi release
        # yiqilib FAILED bo'lgan — PENDING event yo'q. Backstop sweep topib
        # ozod qiladi.
        hold_deposit(payment)
        self._cancel(payment)

        result = reconcile_pending_payments.delay().result

        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.RELEASED
        assert result["released_cancelled"] == 1

    def test_sweep_release_failure_retried_next_cycle(self, payment):
        # Sweep'dagi provayder xatosi taskni yiqitmaydi; keyingi sikl qayta uradi.
        hold_deposit(payment)
        self._cancel(payment)

        FakePaymentProvider.fail_next = True
        result = reconcile_pending_payments.delay().result
        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.HELD  # bu safar bo'lmadi
        assert result["released_cancelled"] == 0

        result = reconcile_pending_payments.delay().result  # keyingi sikl
        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.RELEASED
        assert result["released_cancelled"] == 1


class TestCaptureAmountConsistency:
    """Capture kaliti amount'siz — kalit↔summa mosligi event-intent orqali."""

    def test_failed_retry_updates_intent_amount(self, payment):
        # 1-urinish (100) provayderda yiqildi; orada incident qo'shilib summa
        # 150 bo'ldi. FAILED = provayder hech narsa qilmagan → intent yangilanadi.
        from apps.payments.services import settle_deposit

        hold_deposit(payment)
        FakePaymentProvider.fail_next = True
        with pytest.raises(PaymentError):
            settle_deposit(payment, deduction=Decimal("100.00"))
        event = PaymentEvent.objects.get(kind="capture")
        assert event.status == EventStatus.FAILED
        assert event.amount == Decimal("100.00")

        settle_deposit(payment, deduction=Decimal("150.00"))

        payment.refresh_from_db()
        event.refresh_from_db()
        assert payment.deposit_status == DepositStatus.CAPTURED
        assert payment.deposit_captured == Decimal("150.00")
        # Audit yozuvi provayderga yuborilgan summa bilan mos.
        assert event.amount == Decimal("150.00")
        assert event.status == EventStatus.CONFIRMED

    def test_indoubt_pending_first_intent_wins(self, payment):
        # PENDING = provayder ESKI summa (100) bilan chaqirilgan bo'lishi mumkin
        # (crash in-doubt). Kalit bo'yicha replay o'sha natijani qaytaradi —
        # qayta hisoblangan 150 emas, birinchi intent (100) yoziladi.
        from apps.payments.services import settle_deposit

        hold_deposit(payment)
        PaymentEvent.objects.create(
            payment=payment,
            kind="capture",
            status=EventStatus.PENDING,
            idempotency_key=f"capture:{payment.booking_id}",
            amount=Decimal("100.00"),
        )

        settle_deposit(payment, deduction=Decimal("150.00"))

        payment.refresh_from_db()
        event = PaymentEvent.objects.get(kind="capture")
        assert payment.deposit_captured == Decimal("100.00")
        assert event.amount == Decimal("100.00")
        assert event.status == EventStatus.CONFIRMED


# --- Payout (M7.3) ------------------------------------------------------------
def _complete_flow(payment):
    """Ijarani to'liq yakunlaydi (confirm → start → return) va booking qaytaradi."""
    booking = payment.booking
    owner = booking.car.owner
    booking_services.confirm_booking(booking, by_user=owner)
    booking_services.start_booking(booking, by_user=owner)
    booking_services.return_booking(booking, by_user=owner)
    booking.refresh_from_db()
    return booking


class TestPayoutCreation:
    def test_created_on_return_with_commission(self, payment, settings):
        settings.PLATFORM_COMMISSION_RATE = Decimal("0.15")
        booking = _complete_flow(payment)

        payout = booking.payout
        # total_price = 2 kun * 100.00 = 200.00
        assert payout.gross_amount == Decimal("200.00")
        assert payout.commission_amount == Decimal("30.00")  # 200 * 0.15
        assert payout.net_amount == Decimal("170.00")
        assert payout.owner_id == booking.car.owner_id
        assert payout.status == "pending"
        assert payout.paid_at is None

    def test_idempotent_single_payout(self, payment):
        from apps.payments.models import Payout
        from apps.payments.services import create_payout_for_booking

        booking = _complete_flow(payment)
        create_payout_for_booking(booking)  # takror chaqiruv — yangi yozuv yo'q
        assert Payout.objects.filter(booking=booking).count() == 1

    def test_commission_rounding(self, settings):
        from apps.payments.services import create_payout_for_booking

        settings.PLATFORM_COMMISSION_RATE = Decimal("0.15")
        renter = UserFactory(is_verified=True)
        car = CarFactory(price_per_day=Decimal("33.33"), deposit_amount=Decimal("10.00"))
        booking = booking_services.create_booking(
            renter=renter, car=car, start_date=TODAY, end_date=TODAY
        )
        payout = create_payout_for_booking(booking)
        # 33.33 * 0.15 = 4.9995 → 5.00 (kvantlash 0.01)
        assert payout.commission_amount == Decimal("5.00")
        assert payout.net_amount == Decimal("28.33")


class TestPayoutApi:
    @staticmethod
    def _auth(client, user):
        from rest_framework_simplejwt.tokens import RefreshToken

        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}"
        )
        return client

    @pytest.fixture
    def payout(self, payment):
        booking = _complete_flow(payment)
        return booking.payout

    @pytest.fixture
    def admin(self):
        from apps.accounts.models import Role

        return UserFactory(role=Role.ADMIN, is_staff=True)

    def test_owner_sees_only_own(self, api_client, payout):
        # Boshqa owner'ning payout'i.
        other_renter = UserFactory(is_verified=True)
        other_car = CarFactory(price_per_day=Decimal("70.00"), deposit_amount=Decimal("10.00"))
        other_booking = booking_services.create_booking(
            renter=other_renter, car=other_car, start_date=TODAY, end_date=TODAY
        )
        _complete_flow(other_booking.payment)

        self._auth(api_client, payout.owner)
        resp = api_client.get("/api/payouts")
        assert resp.status_code == 200
        assert resp.data["count"] == 1
        row = resp.data["results"][0]
        assert row["id"] == str(payout.id)
        # Pul — string (DRF DecimalField).
        assert row["net_amount"] == "170.00"

    def test_admin_sees_all(self, api_client, payout, admin):
        self._auth(api_client, admin)
        resp = api_client.get("/api/payouts")
        assert resp.status_code == 200
        assert resp.data["count"] >= 1

    def test_mark_paid_admin_only(self, api_client, payout, admin):
        self._auth(api_client, payout.owner)  # owner — admin emas
        resp = api_client.post(f"/api/payouts/{payout.id}/mark-paid")
        assert resp.status_code == 403
        payout.refresh_from_db()
        assert payout.status == "pending"

        self._auth(api_client, admin)
        resp = api_client.post(f"/api/payouts/{payout.id}/mark-paid")
        assert resp.status_code == 200
        assert resp.data["status"] == "paid"
        payout.refresh_from_db()
        assert payout.paid_by_id == admin.id
        assert payout.paid_at is not None

    def test_mark_paid_idempotent(self, api_client, payout, admin):
        self._auth(api_client, admin)
        first = api_client.post(f"/api/payouts/{payout.id}/mark-paid")
        paid_at = first.data["paid_at"]
        second = api_client.post(f"/api/payouts/{payout.id}/mark-paid")
        assert second.status_code == 200
        assert second.data["paid_at"] == paid_at  # o'zgarishsiz
