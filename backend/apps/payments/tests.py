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
