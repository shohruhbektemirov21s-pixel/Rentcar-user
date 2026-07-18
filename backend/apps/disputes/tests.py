"""Dispute (M5) testlari — ochish qoidalari, admin hal qilish, zalog qaytarish.

DB-li testlar CI'da ishlaydi (PostGIS kerak). Servis qatlami (biznes-qoidalar)
ham, API qatlami (ruxsatlar, statuslar) ham qamrab olingan.
"""
from decimal import Decimal

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.factories import UserFactory
from apps.accounts.models import Role
from apps.bookings.models import BookingStatus
from apps.chat.factories import ChatBookingFactory
from apps.common.exceptions import DomainError
from apps.disputes import services
from apps.disputes.models import DisputeStatus
from apps.payments.models import (
    DepositStatus,
    Payment,
    PaymentEvent,
    RentStatus,
)
from apps.payments.services import refund_captured_deposit

pytestmark = pytest.mark.django_db


def _auth(client, user):
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _make_payment(booking, *, deposit_status, captured=Decimal("0")):
    return Payment.objects.create(
        booking=booking,
        rent_amount=booking.total_price,
        deposit_amount=booking.deposit_amount,
        deposit_captured=captured,
        deposit_status=deposit_status,
        rent_status=RentStatus.PAID,
    )


@pytest.fixture
def booking_captured():
    """Yakunlangan ijara + ushlangan zalog — nizo ochish uchun tayyor holat."""
    booking = ChatBookingFactory(status=BookingStatus.COMPLETED)
    _make_payment(
        booking, deposit_status=DepositStatus.CAPTURED, captured=Decimal("30000.00")
    )
    return booking


@pytest.fixture
def renter(booking_captured):
    return booking_captured.renter


@pytest.fixture
def admin():
    return UserFactory(role=Role.ADMIN, is_staff=True)


# --- Servis: nizo ochish qoidalari -------------------------------------------
class TestOpenDispute:
    def test_opens_when_completed_and_captured(self, booking_captured, renter):
        dispute = services.open_dispute(
            booking=booking_captured, user=renter, reason="Shikast yo'q edi"
        )
        assert dispute.status == DisputeStatus.PENDING
        assert dispute.opened_by_id == renter.id

    def test_rejected_when_not_completed(self, renter):
        booking = ChatBookingFactory(renter=renter, status=BookingStatus.ACTIVE)
        _make_payment(booking, deposit_status=DepositStatus.CAPTURED)
        with pytest.raises(DomainError):
            services.open_dispute(booking=booking, user=renter, reason="e'tiroz")

    def test_rejected_when_deposit_not_captured(self, renter):
        booking = ChatBookingFactory(renter=renter, status=BookingStatus.COMPLETED)
        _make_payment(booking, deposit_status=DepositStatus.HELD)
        with pytest.raises(DomainError):
            services.open_dispute(booking=booking, user=renter, reason="e'tiroz")

    def test_rejected_when_no_payment(self, renter):
        booking = ChatBookingFactory(renter=renter, status=BookingStatus.COMPLETED)
        with pytest.raises(DomainError):
            services.open_dispute(booking=booking, user=renter, reason="e'tiroz")

    def test_empty_reason_rejected(self, booking_captured, renter):
        with pytest.raises(DomainError):
            services.open_dispute(booking=booking_captured, user=renter, reason="   ")

    def test_duplicate_pending_blocked(self, booking_captured, renter):
        services.open_dispute(booking=booking_captured, user=renter, reason="1")
        with pytest.raises(DomainError):
            services.open_dispute(booking=booking_captured, user=renter, reason="2")

    def test_stranger_cannot_open(self, booking_captured):
        stranger = UserFactory()
        with pytest.raises(DomainError):
            services.open_dispute(
                booking=booking_captured, user=stranger, reason="men ochaman"
            )


# --- Servis: admin hal qiladi -------------------------------------------------
class TestResolveDispute:
    def _open(self, booking, renter):
        return services.open_dispute(booking=booking, user=renter, reason="e'tiroz")

    def test_release_refunds_deposit(self, booking_captured, renter, admin):
        dispute = self._open(booking_captured, renter)
        resolved = services.resolve_dispute(
            dispute=dispute, admin=admin, outcome="release"
        )
        assert resolved.status == DisputeStatus.RESOLVED_RELEASE
        booking_captured.payment.refresh_from_db()
        assert booking_captured.payment.deposit_status == DepositStatus.RELEASED
        assert booking_captured.payment.deposit_captured == Decimal("0")

    def test_capture_keeps_deposit(self, booking_captured, renter, admin):
        dispute = self._open(booking_captured, renter)
        resolved = services.resolve_dispute(
            dispute=dispute, admin=admin, outcome="capture"
        )
        assert resolved.status == DisputeStatus.RESOLVED_CAPTURE
        booking_captured.payment.refresh_from_db()
        assert booking_captured.payment.deposit_status == DepositStatus.CAPTURED

    def test_reject_keeps_deposit(self, booking_captured, renter, admin):
        dispute = self._open(booking_captured, renter)
        resolved = services.resolve_dispute(
            dispute=dispute, admin=admin, outcome="reject"
        )
        assert resolved.status == DisputeStatus.REJECTED
        booking_captured.payment.refresh_from_db()
        assert booking_captured.payment.deposit_status == DepositStatus.CAPTURED

    def test_resolve_twice_blocked(self, booking_captured, renter, admin):
        dispute = self._open(booking_captured, renter)
        services.resolve_dispute(dispute=dispute, admin=admin, outcome="reject")
        with pytest.raises(DomainError):
            services.resolve_dispute(dispute=dispute, admin=admin, outcome="release")

    def test_invalid_outcome_rejected(self, booking_captured, renter, admin):
        dispute = self._open(booking_captured, renter)
        with pytest.raises(DomainError):
            services.resolve_dispute(dispute=dispute, admin=admin, outcome="bekor")

    def test_conflicting_outcome_after_claim_blocked(self, booking_captured, renter, admin):
        """Race himoyasi (audit H3): nizo claim qilingach, qarama-qarshi qaror
        xato oladi va yutgan qarorga zid refund BAJARILMAYDI."""
        dispute = self._open(booking_captured, renter)
        services.resolve_dispute(dispute=dispute, admin=admin, outcome="capture")

        with pytest.raises(services.DisputeError):
            services.resolve_dispute(dispute=dispute, admin=admin, outcome="release")

        dispute.refresh_from_db()
        assert dispute.status == DisputeStatus.RESOLVED_CAPTURE
        booking_captured.payment.refresh_from_db()
        # Yutgan qaror capture — pul qaytarilmagan.
        assert booking_captured.payment.deposit_status == DepositStatus.CAPTURED

    def test_release_refund_failure_retryable_same_outcome(
        self, booking_captured, renter, admin
    ):
        """Refund yiqilsa nizo claim'da qoladi; xuddi shu outcome bilan qayta
        chaqirish faqat refundni qayta uradi, boshqa outcome esa bloklanadi."""
        from apps.payments.providers import PaymentError
        from apps.payments.providers.fake import FakePaymentProvider

        dispute = self._open(booking_captured, renter)
        FakePaymentProvider.fail_next = True
        with pytest.raises(PaymentError):
            services.resolve_dispute(dispute=dispute, admin=admin, outcome="release")

        dispute.refresh_from_db()
        booking_captured.payment.refresh_from_db()
        assert dispute.status == DisputeStatus.RESOLVED_RELEASE  # claim yozilgan
        assert booking_captured.payment.deposit_status == DepositStatus.CAPTURED

        services.resolve_dispute(dispute=dispute, admin=admin, outcome="release")
        booking_captured.payment.refresh_from_db()
        assert booking_captured.payment.deposit_status == DepositStatus.RELEASED

        with pytest.raises(services.DisputeError):
            services.resolve_dispute(dispute=dispute, admin=admin, outcome="capture")


# --- Servis: refund idempotent -----------------------------------------------
class TestRefundIdempotent:
    def test_refund_captured_deposit_is_idempotent(self, booking_captured):
        payment = booking_captured.payment
        refund_captured_deposit(payment)
        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.RELEASED
        refunds_after_first = PaymentEvent.objects.filter(
            payment=payment, kind="refund"
        ).count()

        # Qayta chaqirilsa provayder ikkinchi marta chaqirilmaydi, yangi event yo'q.
        refund_captured_deposit(payment)
        payment.refresh_from_db()
        assert payment.deposit_status == DepositStatus.RELEASED
        assert (
            PaymentEvent.objects.filter(payment=payment, kind="refund").count()
            == refunds_after_first
        )


# --- API: uchidan-uchiga ------------------------------------------------------
class TestDisputeApi:
    def _open_url(self, booking_id):
        return f"/api/bookings/{booking_id}/dispute"

    def test_open_dispute_endpoint(self, api_client, booking_captured, renter):
        _auth(api_client, renter)
        resp = api_client.post(
            self._open_url(booking_captured.id), {"reason": "Shikast yo'q"}
        )
        assert resp.status_code == 201
        assert resp.data["status"] == DisputeStatus.PENDING

    def test_open_unknown_booking_404(self, api_client, renter):
        _auth(api_client, renter)
        resp = api_client.post(
            self._open_url("00000000-0000-0000-0000-000000000000"),
            {"reason": "x"},
        )
        assert resp.status_code == 404

    def test_stranger_open_forbidden(self, api_client, booking_captured):
        stranger = UserFactory()
        _auth(api_client, stranger)
        resp = api_client.post(
            self._open_url(booking_captured.id), {"reason": "men"}
        )
        assert resp.status_code in (403, 409)

    def test_list_scoped_to_user(self, api_client, booking_captured, renter):
        mine = services.open_dispute(
            booking=booking_captured, user=renter, reason="meniki"
        )
        # Boshqa foydalanuvchining nizosi.
        other_booking = ChatBookingFactory(status=BookingStatus.COMPLETED)
        _make_payment(other_booking, deposit_status=DepositStatus.CAPTURED)
        services.open_dispute(
            booking=other_booking, user=other_booking.renter, reason="begona"
        )

        _auth(api_client, renter)
        resp = api_client.get("/api/disputes")
        assert resp.status_code == 200
        ids = {d["id"] for d in resp.data["results"]}
        assert str(mine.id) in ids
        assert len(ids) == 1  # faqat o'zinikini ko'radi

    def test_admin_sees_all_disputes(self, api_client, booking_captured, renter, admin):
        services.open_dispute(booking=booking_captured, user=renter, reason="x")
        _auth(api_client, admin)
        resp = api_client.get("/api/disputes")
        assert resp.status_code == 200
        assert resp.data["count"] >= 1

    def test_admin_resolve_endpoint(self, api_client, booking_captured, renter, admin):
        dispute = services.open_dispute(
            booking=booking_captured, user=renter, reason="x"
        )
        _auth(api_client, admin)
        resp = api_client.post(
            f"/api/disputes/{dispute.id}/resolve", {"outcome": "release"}
        )
        assert resp.status_code == 200
        assert resp.data["status"] == DisputeStatus.RESOLVED_RELEASE
        booking_captured.payment.refresh_from_db()
        assert booking_captured.payment.deposit_status == DepositStatus.RELEASED

    def test_non_admin_resolve_forbidden(
        self, api_client, booking_captured, renter
    ):
        dispute = services.open_dispute(
            booking=booking_captured, user=renter, reason="x"
        )
        _auth(api_client, renter)  # oddiy ijarachi — admin emas
        resp = api_client.post(
            f"/api/disputes/{dispute.id}/resolve", {"outcome": "release"}
        )
        assert resp.status_code == 403
        # Zalog o'zgarmagan.
        booking_captured.payment.refresh_from_db()
        assert booking_captured.payment.deposit_status == DepositStatus.CAPTURED

    def test_detail_forbidden_for_stranger(
        self, api_client, booking_captured, renter
    ):
        dispute = services.open_dispute(
            booking=booking_captured, user=renter, reason="x"
        )
        stranger = UserFactory()
        _auth(api_client, stranger)
        resp = api_client.get(f"/api/disputes/{dispute.id}")
        assert resp.status_code == 404  # scope tashqarisi → topilmadi


# --- M7.4: type + image ---------------------------------------------------------
class TestDisputeTypeAndImage:
    def _image(self):
        import io

        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (10, 10), "green").save(buf, "JPEG")
        buf.seek(0)
        buf.name = "proof.jpg"
        return buf

    def test_default_type_is_deposit(self, booking_captured, renter):
        dispute = services.open_dispute(
            booking=booking_captured, user=renter, reason="eski oqim"
        )
        assert dispute.type == "deposit"
        assert not dispute.image

    def test_open_with_type_via_api(self, api_client, booking_captured, renter):
        _auth(api_client, renter)
        resp = api_client.post(
            f"/api/bookings/{booking_captured.id}/dispute",
            {"reason": "Shikast biz emas", "type": "damage"},
        )
        assert resp.status_code == 201
        assert resp.data["type"] == "damage"
        assert resp.data["image_url"] is None

    def test_open_with_image_multipart(self, api_client, booking_captured, renter):
        _auth(api_client, renter)
        resp = api_client.post(
            f"/api/bookings/{booking_captured.id}/dispute",
            {"reason": "Dalil bilan", "type": "other", "image": self._image()},
            format="multipart",
        )
        assert resp.status_code == 201
        assert resp.data["type"] == "other"
        assert resp.data["image_url"]

    def test_invalid_type_rejected(self, api_client, booking_captured, renter):
        _auth(api_client, renter)
        resp = api_client.post(
            f"/api/bookings/{booking_captured.id}/dispute",
            {"reason": "x", "type": "boshqa-tur"},
        )
        assert resp.status_code == 400
