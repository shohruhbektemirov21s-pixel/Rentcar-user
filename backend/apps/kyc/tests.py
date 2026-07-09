import pytest
from django.urls import reverse

from apps.kyc.models import KycProfile, MyIdStatus
from apps.kyc.providers.base import KycResult
from apps.kyc.providers.fake import FakeKycProvider
from apps.kyc.services import start_verification

pytestmark = pytest.mark.django_db


class TestKycService:
    def test_successful_verification_marks_user_verified(self, user):
        assert user.is_verified is False
        profile = start_verification(user)
        assert profile.myid_status == MyIdStatus.VERIFIED
        assert profile.license_verified is True
        user.refresh_from_db()
        assert user.is_verified is True
        assert user.can_rent is True

    def test_rejected_when_license_not_verified(self, user):
        FakeKycProvider.next_result = KycResult(
            verified=True, passport_no="AA1", license_no="", license_verified=False
        )
        profile = start_verification(user)
        assert profile.myid_status == MyIdStatus.REJECTED
        user.refresh_from_db()
        assert user.is_verified is False

    def test_verification_is_idempotent(self, user):
        start_verification(user)
        profile = start_verification(user)  # ikkinchi marta — qayta ishlamaydi
        assert profile.myid_status == MyIdStatus.VERIFIED


class TestKycApi:
    def test_start_requires_auth(self, api_client):
        assert api_client.post(reverse("kyc:myid-start")).status_code == 401

    def test_start_and_status(self, auth_client):
        resp = auth_client.post(reverse("kyc:myid-start"))
        assert resp.status_code == 200
        assert resp.data["myid_status"] == MyIdStatus.VERIFIED

        status = auth_client.get(reverse("kyc:status"))
        assert status.data["license_verified"] is True

    def test_status_masks_document_numbers(self, auth_client):
        auth_client.post(reverse("kyc:myid-start"))
        profile = KycProfile.objects.get(user=auth_client.user)
        resp = auth_client.get(reverse("kyc:status"))
        assert resp.data["passport_no"].startswith("***")
        assert profile.passport_no[-4:] in resp.data["passport_no"]
