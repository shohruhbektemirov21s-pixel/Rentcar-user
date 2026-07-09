"""Chat (M4) testlari — REST xona/xabar oqimi va WebSocket real-time.

DB-li testlar CI'da ishlaydi (PostGIS kerak). WebSocket testlari
`channels.testing.WebsocketCommunicator` + `InMemoryChannelLayer` (test
settings) bilan haqiqiy consumer'ni ishga tushiradi.
"""
import pytest
from asgiref.sync import sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.factories import UserFactory
from apps.chat.factories import ChatRoomFactory, MessageFactory
from apps.chat.middleware import JWTAuthMiddleware
from apps.chat.models import Message
from apps.chat.routing import websocket_urlpatterns

pytestmark = pytest.mark.django_db

ROOMS_URL = "/api/chat/rooms"


def _messages_url(room_id) -> str:
    return f"/api/chat/rooms/{room_id}/messages"


def _read_url(room_id) -> str:
    return f"/api/chat/rooms/{room_id}/read"


def _auth(client, user):
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.fixture
def room():
    return ChatRoomFactory()


@pytest.fixture
def renter(room):
    return room.booking.renter


@pytest.fixture
def owner(room):
    return room.booking.car.owner


@pytest.fixture
def stranger():
    return UserFactory()


# --- REST: xona get-or-create -------------------------------------------------
class TestRoomGetOrCreate:
    def test_post_creates_then_is_idempotent(self, api_client, room, renter):
        _auth(api_client, renter)
        booking_id = str(room.booking_id)

        # Xona allaqachon fixture'da mavjud → birinchi POST 200 (get), ikkinchi ham 200.
        r1 = api_client.post(ROOMS_URL, {"booking": booking_id})
        assert r1.status_code == 200
        r2 = api_client.post(ROOMS_URL, {"booking": booking_id})
        assert r2.status_code == 200
        assert r1.data["id"] == r2.data["id"] == str(room.id)

    def test_post_creates_room_when_missing(self, api_client, renter):
        # Xonasiz booking uchun POST → 201 (created).
        from apps.chat.factories import ChatBookingFactory

        booking = ChatBookingFactory(renter=renter)
        _auth(api_client, renter)
        resp = api_client.post(ROOMS_URL, {"booking": str(booking.id)})
        assert resp.status_code == 201
        assert resp.data["booking"] == str(booking.id)

    def test_stranger_cannot_create_room_for_foreign_booking(
        self, api_client, room, stranger
    ):
        _auth(api_client, stranger)
        resp = api_client.post(ROOMS_URL, {"booking": str(room.booking_id)})
        # Ishtirokchi bo'lmagan foydalanuvchi — ruxsat yo'q.
        assert resp.status_code in (403, 404, 409)


# --- REST: ro'yxat va peer ----------------------------------------------------
class TestRoomList:
    def test_list_returns_only_participant_rooms(
        self, api_client, room, renter, owner
    ):
        other_room = ChatRoomFactory()  # renter ishtirok etmagan boshqa xona
        _auth(api_client, renter)
        resp = api_client.get(ROOMS_URL)
        assert resp.status_code == 200
        ids = {r["id"] for r in resp.data["results"]}
        assert str(room.id) in ids
        assert str(other_room.id) not in ids

    def test_peer_is_the_other_participant(self, api_client, room, renter, owner):
        _auth(api_client, renter)
        resp = api_client.get(ROOMS_URL)
        entry = next(r for r in resp.data["results"] if r["id"] == str(room.id))
        assert entry["peer"]["id"] == str(owner.id)

    def test_last_message_annotation_reflects_newest(
        self, api_client, room, renter, owner
    ):
        MessageFactory(room=room, sender=renter, text="birinchi")
        newest = MessageFactory(room=room, sender=owner, text="oxirgi")
        _auth(api_client, renter)
        resp = api_client.get(ROOMS_URL)
        entry = next(r for r in resp.data["results"] if r["id"] == str(room.id))
        assert entry["last_message"]["text"] == "oxirgi"
        assert entry["last_message"]["sender"] == str(newest.sender_id)


# --- REST: xabar yaratish/o'qish ---------------------------------------------
class TestMessages:
    def test_create_message_via_rest(self, api_client, room, renter):
        _auth(api_client, renter)
        resp = api_client.post(_messages_url(room.id), {"text": "Assalomu alaykum"})
        assert resp.status_code == 201
        assert resp.data["text"] == "Assalomu alaykum"
        assert Message.objects.filter(room=room, text="Assalomu alaykum").exists()

    def test_empty_message_rejected(self, api_client, room, renter):
        _auth(api_client, renter)
        resp = api_client.post(_messages_url(room.id), {"text": "   "})
        assert resp.status_code == 409  # DomainError: bo'sh xabar

    def test_messages_ordered_oldest_first(self, api_client, room, renter, owner):
        m1 = MessageFactory(room=room, sender=renter, text="1")
        m2 = MessageFactory(room=room, sender=owner, text="2")
        m3 = MessageFactory(room=room, sender=renter, text="3")
        _auth(api_client, renter)
        resp = api_client.get(_messages_url(room.id))
        ids = [m["id"] for m in resp.data["results"]]
        assert ids == [str(m1.id), str(m2.id), str(m3.id)]

    def test_unread_count_excludes_own_messages(
        self, api_client, room, renter, owner
    ):
        # Owner ikki xabar yuboradi → renter uchun unread=2, owner uchun 0.
        MessageFactory(room=room, sender=owner)
        MessageFactory(room=room, sender=owner)
        MessageFactory(room=room, sender=renter)  # renter'ning o'zi — sanalmaydi

        _auth(api_client, renter)
        resp = api_client.get(ROOMS_URL)
        entry = next(r for r in resp.data["results"] if r["id"] == str(room.id))
        assert entry["unread_count"] == 2

        _auth(api_client, owner)
        resp = api_client.get(ROOMS_URL)
        entry = next(r for r in resp.data["results"] if r["id"] == str(room.id))
        assert entry["unread_count"] == 1  # renter'ning bitta xabari

    def test_read_marks_peer_messages_read(self, api_client, room, renter, owner):
        MessageFactory(room=room, sender=owner)
        MessageFactory(room=room, sender=owner)
        _auth(api_client, renter)

        resp = api_client.post(_read_url(room.id))
        assert resp.status_code == 200
        assert resp.data["updated"] == 2

        # Endi unread 0.
        resp = api_client.get(ROOMS_URL)
        entry = next(r for r in resp.data["results"] if r["id"] == str(room.id))
        assert entry["unread_count"] == 0


# --- REST: IDOR / kirish nazorati (404 konvensiyasi) -------------------------
class TestAccessControl:
    def test_stranger_gets_404_on_messages(self, api_client, room, stranger):
        _auth(api_client, stranger)
        resp = api_client.get(_messages_url(room.id))
        assert resp.status_code == 404  # mavjudlikni oshkor qilmaymiz

    def test_stranger_gets_404_on_read(self, api_client, room, stranger):
        _auth(api_client, stranger)
        resp = api_client.post(_read_url(room.id))
        assert resp.status_code == 404

    def test_missing_room_gives_404(self, api_client, renter):
        _auth(api_client, renter)
        resp = api_client.get(_messages_url("00000000-0000-0000-0000-000000000000"))
        assert resp.status_code == 404

    def test_anonymous_denied(self, api_client, room):
        resp = api_client.get(ROOMS_URL)
        assert resp.status_code == 401


# --- WebSocket: real-time -----------------------------------------------------
def _ws_app():
    return JWTAuthMiddleware(URLRouter(websocket_urlpatterns))


@sync_to_async
def _setup_room():
    room = ChatRoomFactory()
    renter = room.booking.renter
    owner = room.booking.car.owner
    renter_token = str(RefreshToken.for_user(renter).access_token)
    owner_token = str(RefreshToken.for_user(owner).access_token)
    return str(room.id), renter_token, owner_token


@sync_to_async
def _message_count(room_id) -> int:
    return Message.objects.filter(room_id=room_id).count()


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
class TestChatWebSocket:
    async def test_valid_token_connects_sends_and_persists(self):
        room_id, renter_token, _ = await _setup_room()
        comm = WebsocketCommunicator(_ws_app(), f"/ws/chat/{room_id}/?token={renter_token}")
        connected, _code = await comm.connect()
        assert connected is True

        await comm.send_json_to({"text": "Salom"})
        event = await comm.receive_json_from()
        assert event["type"] == "message"
        assert event["message"]["text"] == "Salom"

        # Xabar DB'ga saqlangan.
        assert await _message_count(room_id) == 1
        await comm.disconnect()

    async def test_message_reaches_both_participants(self):
        room_id, renter_token, owner_token = await _setup_room()
        renter_ws = WebsocketCommunicator(_ws_app(), f"/ws/chat/{room_id}/?token={renter_token}")
        owner_ws = WebsocketCommunicator(_ws_app(), f"/ws/chat/{room_id}/?token={owner_token}")
        assert (await renter_ws.connect())[0] is True
        assert (await owner_ws.connect())[0] is True

        await renter_ws.send_json_to({"text": "Hammaga"})

        for ws in (renter_ws, owner_ws):
            event = await ws.receive_json_from()
            assert event["type"] == "message"
            assert event["message"]["text"] == "Hammaga"

        await renter_ws.disconnect()
        await owner_ws.disconnect()

    async def test_invalid_token_closes_4401(self):
        room_id, _renter_token, _ = await _setup_room()
        comm = WebsocketCommunicator(_ws_app(), f"/ws/chat/{room_id}/?token=invalid.jwt.token")
        connected, code = await comm.connect()
        assert connected is False
        assert code == 4401

    async def test_missing_token_closes_4401(self):
        room_id, _renter_token, _ = await _setup_room()
        comm = WebsocketCommunicator(_ws_app(), f"/ws/chat/{room_id}/")
        connected, code = await comm.connect()
        assert connected is False
        assert code == 4401

    async def test_non_participant_closes_4401(self):
        room_id, _renter_token, _ = await _setup_room()
        stranger_token = await sync_to_async(
            lambda: str(RefreshToken.for_user(UserFactory()).access_token)
        )()
        comm = WebsocketCommunicator(_ws_app(), f"/ws/chat/{room_id}/?token={stranger_token}")
        connected, code = await comm.connect()
        assert connected is False
        assert code == 4401
