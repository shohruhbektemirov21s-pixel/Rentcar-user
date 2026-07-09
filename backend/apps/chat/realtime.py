"""WebSocket guruhiga xabar tarqatish yordamchilari.

REST orqali yaratilgan xabar / o'qildi hodisasi ham real-time ulangan
mijozlarga yetib borishi uchun channel layer guruhiga yuboriladi.
"""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def room_group(room_id) -> str:
    return f"chat_{room_id}"


def broadcast_message(room_id, message_data: dict) -> None:
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(
        room_group(room_id), {"type": "chat.message", "message": message_data}
    )


def broadcast_read(room_id, by_user_id) -> None:
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(
        room_group(room_id), {"type": "chat.read", "by": str(by_user_id)}
    )
