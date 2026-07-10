import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.factories import UserFactory


@pytest.fixture(autouse=True)
def _reset_fakes():
    """Har testdan oldin soxta provayderlarning global holatini tozalaydi."""
    from apps.kyc.providers.fake import FakeKycProvider
    from apps.notifications.push.fake import FakePushProvider
    from apps.notifications.sms.fake import FakeSmsProvider
    from apps.payments.providers.fake import FakePaymentProvider

    FakeSmsProvider.outbox.clear()
    FakePushProvider.outbox.clear()
    FakeKycProvider.next_result = None
    FakePaymentProvider.fail_next = False
    FakePaymentProvider.calls.clear()
    yield


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def auth_client(api_client, user):
    """JWT bilan autentifikatsiya qilingan mijoz."""
    token = RefreshToken.for_user(user).access_token
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    api_client.user = user
    return api_client
