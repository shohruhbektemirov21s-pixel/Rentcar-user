"""Push bildirishnoma testlari (backend audit 🔴 #2 yopilishi).

DB-li testlar CI'da ishlaydi (PostGIS). `CELERY_TASK_ALWAYS_EAGER=True` (test
settings) — `send_push.delay(...)` inline bajariladi va `FakePushProvider.outbox`
orqali tekshiriladi. `notify_user` `transaction.on_commit` ishlatgani uchun
`django_capture_on_commit_callbacks` bilan sinaladi.
"""
import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.factories import UserFactory
from apps.notifications import services
from apps.notifications.models import Platform, PushToken
from apps.notifications.push.fake import FakePushProvider
from apps.notifications.tasks import send_push

pytestmark = pytest.mark.django_db

TOKENS_URL = "/api/notifications/push-tokens"
VALID = "ExponentPushToken[aaaaaaaaaaaaaaaaaaaaaa]"


def _auth(client, user):
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


# --- API: register / unregister -------------------------------------------
def test_register_token_requires_auth(api_client):
    resp = api_client.post(TOKENS_URL, {"token": VALID}, format="json")
    assert resp.status_code == 401


def test_register_token_creates_active(auth_client, user):
    resp = auth_client.post(
        TOKENS_URL, {"token": VALID, "platform": "ios"}, format="json"
    )
    assert resp.status_code == 201
    obj = PushToken.objects.get(token=VALID)
    assert obj.user_id == user.id
    assert obj.platform == Platform.IOS
    assert obj.is_active is True


def test_register_is_idempotent(auth_client, user):
    auth_client.post(TOKENS_URL, {"token": VALID}, format="json")
    auth_client.post(TOKENS_URL, {"token": VALID}, format="json")
    assert PushToken.objects.filter(token=VALID).count() == 1


def test_register_transfers_ownership(auth_client, user):
    """Bir qurilma boshqa hisobga kirsa — token yangi egaga ko'chadi."""
    other = UserFactory()
    services.register_token(user=other, token=VALID)
    auth_client.post(TOKENS_URL, {"token": VALID}, format="json")
    obj = PushToken.objects.get(token=VALID)
    assert obj.user_id == user.id
    assert PushToken.objects.filter(token=VALID).count() == 1


def test_unregister_deactivates(auth_client, user):
    services.register_token(user=user, token=VALID)
    resp = auth_client.delete(TOKENS_URL, {"token": VALID}, format="json")
    assert resp.status_code == 204
    assert PushToken.objects.get(token=VALID).is_active is False


# --- send_push task --------------------------------------------------------
def test_send_push_delivers_to_provider():
    send_push(VALID, "Salom", "Test", {"type": "chat"})
    assert len(FakePushProvider.outbox) == 1
    assert FakePushProvider.outbox[0].title == "Salom"


def test_send_push_invalid_token_deactivates(user):
    bad = "ExponentPushToken[invalid]"
    services.register_token(user=user, token=bad)
    result = send_push(bad, "t", "b", {})
    assert result == "device-not-registered"
    assert PushToken.objects.get(token=bad).is_active is False


# --- notify_user fan-out ---------------------------------------------------
def test_notify_user_fans_out_to_active_tokens(user, django_capture_on_commit_callbacks):
    services.register_token(user=user, token=VALID)
    services.register_token(user=user, token="ExponentPushToken[bbbbbbbbbbbbbbbbbbbbbb]")
    # Faolsizga yubormasligini tekshiramiz.
    services.register_token(user=user, token="ExponentPushToken[cccccccccccccccccccccc]")
    services.deactivate_token(token="ExponentPushToken[cccccccccccccccccccccc]")

    with django_capture_on_commit_callbacks(execute=True):
        services.notify_user(user.id, title="X", body="Y")

    assert len(FakePushProvider.outbox) == 2


def test_notify_user_no_tokens_is_noop(user, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        services.notify_user(user.id, title="X", body="Y")
    assert FakePushProvider.outbox == []
