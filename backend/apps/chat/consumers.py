"""Chat WebSocket consumer (M4).

Ulanish: `ws(s)://<host>/ws/chat/{room_id}/?token=<ACCESS_JWT>`.
Auth JWTAuthMiddleware orqali (scope["user"]). Ishtirokchi bo'lmasa —
`close(code=4401)`. Klient→server: `{"text": "..."}`. Server→klient:
`{"type":"message","message": <Message DTO>}` yoki `{"type":"read","by": ...}`.
"""
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.core.serializers.json import DjangoJSONEncoder

from apps.chat import services
from apps.chat.api.serializers import MessageSerializer
from apps.common.exceptions import DomainError

# Ishtirokchi bo'lmagan yoki autentifikatsiyadan o'tmagan ulanish uchun close kodi.
WS_CLOSE_UNAUTHORIZED = 4401


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get("user")
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]

        if self.user is None or getattr(self.user, "is_anonymous", True):
            await self.close(code=WS_CLOSE_UNAUTHORIZED)
            return

        room = await self._get_room()
        if room is None:
            await self.close(code=WS_CLOSE_UNAUTHORIZED)
            return

        self.room = room
        self.group_name = f"chat_{self.room_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        text = (content.get("text") or "").strip()
        if not text:
            return
        try:
            message = await self._create_message(text)
        except DomainError as exc:
            # Biznes-qoida buzilishi (masalan bo'sh xabar / ruxsat) — ulanishni
            # uzmaymiz, faqat xatoni klientga bildiramiz.
            await self.send_json({"type": "error", "detail": str(exc.detail)})
            return
        data = await self._serialize(message)
        await self.channel_layer.group_send(
            self.group_name, {"type": "chat.message", "message": data}
        )

    # --- Guruh hodisalari → mijozga ----------------------------------------
    async def chat_message(self, event):
        await self.send_json({"type": "message", "message": event["message"]})

    async def chat_read(self, event):
        await self.send_json({"type": "read", "by": event["by"]})

    # --- DB yordamchilari (sync → async) -----------------------------------
    @database_sync_to_async
    def _get_room(self):
        try:
            return services.get_room_for(self.user, self.room_id)
        except Exception:
            return None

    @database_sync_to_async
    def _create_message(self, text):
        return services.create_message(room=self.room, sender=self.user, text=text)

    @database_sync_to_async
    def _serialize(self, message):
        # DTO'da xom UUID qoladi (PrimaryKeyRelatedField `room` uchun) — uni
        # kanal-qatlamiga berishdan OLDIN toza JSON tiplariga keltiramiz:
        # send_json oddiy json.dumps ishlatadi, Redis layer esa msgpack —
        # ikkalasi ham UUID'ni qabul qilmaydi.
        data = MessageSerializer(message).data
        return json.loads(json.dumps(data, cls=DjangoJSONEncoder))
