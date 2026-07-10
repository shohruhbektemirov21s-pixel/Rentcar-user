"""Chat biznes-mantiqi — xona va xabarlar.

REST va WebSocket bir xil shu servislarni chaqiradi. Xonaga faqat booking
ishtirokchisi (renter yoki car.owner) kira oladi; aks holda `ChatAccessDenied`.
"""
from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery
from rest_framework.exceptions import NotFound

from apps.bookings.models import Booking
from apps.common.exceptions import DomainError

from .models import ChatRoom, Message


class ChatAccessDenied(DomainError):
    default_code = "forbidden"
    default_detail = "Bu chatga kirish huquqingiz yo'q."


def _room_queryset():
    return ChatRoom.objects.select_related(
        "booking", "booking__renter", "booking__car", "booking__car__owner"
    )


def is_participant(room: ChatRoom, user_id) -> bool:
    return user_id in room.participant_ids()


@transaction.atomic
def get_or_create_room(*, booking: Booking, user) -> tuple[ChatRoom, bool]:
    """Booking uchun xonani get-or-create. Faqat ishtirokchi chaqira oladi."""
    if user.id not in {booking.renter_id, booking.car.owner_id}:
        raise ChatAccessDenied()
    room, created = ChatRoom.objects.get_or_create(booking=booking)
    return room, created


def list_rooms_for(user):
    """Foydalanuvchi ishtirok etgan xonalar (unread + so'nggi xabar bilan).

    `unread` va `last_message_*` maydonlari annotatsiya orqali bir so'rovda
    olinadi — xona ro'yxatida N+1 so'rov bo'lmasligi uchun (serializer shu
    annotatsiyalardan foydalanadi).
    """
    latest = Message.objects.filter(room=OuterRef("pk")).order_by("-created_at")
    return (
        _room_queryset()
        .filter(Q(booking__renter=user) | Q(booking__car__owner=user))
        .annotate(
            unread=Count(
                "messages",
                filter=Q(messages__is_read=False) & ~Q(messages__sender=user),
            ),
            last_message_text=Subquery(latest.values("text")[:1]),
            last_message_created_at=Subquery(latest.values("created_at")[:1]),
            last_message_sender_id=Subquery(latest.values("sender_id")[:1]),
        )
        .order_by("-updated_at")
    )


def get_room_for(user, room_id) -> ChatRoom:
    """Xonani ID bo'yicha oladi.

    Xona mavjud bo'lmasa YOKI so'rovchi ishtirokchi bo'lmasa — 404 (`NotFound`).
    Begona uchun ham 404 (403 emas) — xonaning mavjudligini oshkor qilmaslik
    uchun; bu disputes/bookings bilan bir xil konvensiya.
    """
    try:
        room = _room_queryset().get(pk=room_id)
    except ChatRoom.DoesNotExist as exc:
        raise NotFound("Chat xonasi topilmadi.") from exc
    if not is_participant(room, user.id):
        raise NotFound("Chat xonasi topilmadi.")
    return room


def unread_count(room: ChatRoom, user_id) -> int:
    return room.messages.filter(is_read=False).exclude(sender_id=user_id).count()


def last_message(room: ChatRoom) -> Message | None:
    return room.messages.order_by("-created_at").first()


@transaction.atomic
def create_message(*, room: ChatRoom, sender, text: str = "", image=None) -> Message:
    """Xabar yaratish (REST va WS uchun yagona nuqta).

    Matn ham, rasm ham bo'sh bo'lsa — xato. `sender` xona ishtirokchisi bo'lishi
    shart.
    """
    if not is_participant(room, sender.id):
        raise ChatAccessDenied()
    text = (text or "").strip()
    if not text and not image:
        raise DomainError("Xabar bo'sh bo'lishi mumkin emas.", code="empty_message")
    message = Message.objects.create(room=room, sender=sender, text=text, image=image)
    # Xona ro'yxatida "so'nggi faollik" bo'yicha saralash uchun updated_at yangilanadi.
    ChatRoom.objects.filter(pk=room.pk).update(updated_at=message.created_at)
    _notify_peer(room=room, sender=sender, message=message)
    return message


def _notify_peer(*, room: ChatRoom, sender, message: Message) -> None:
    """Xabar oluvchi ishtirokchiga push yuboradi (REST va WS uchun bir joyda)."""
    from apps.notifications.services import notify_user

    peer_id = next((pid for pid in room.participant_ids() if pid != sender.id), None)
    if peer_id is None:
        return
    preview = message.text or "📷 Rasm"
    notify_user(
        peer_id,
        title=getattr(sender, "full_name", "") or "Yangi xabar",
        body=preview[:140],
        data={"type": "chat", "room": str(room.id)},
    )


@transaction.atomic
def mark_room_read(*, room: ChatRoom, user) -> int:
    """Boshqa ishtirokchining o'qilmagan xabarlarini o'qilgan deb belgilaydi."""
    if not is_participant(room, user.id):
        raise ChatAccessDenied()
    return (
        room.messages.filter(is_read=False)
        .exclude(sender_id=user.id)
        .update(is_read=True)
    )
