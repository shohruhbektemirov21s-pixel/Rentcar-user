"""Chat xonasi va xabarlar (M4 — real-time chat).

Xona har bir booking uchun bittadan (OneToOne). Ishtirokchilar booking'dan
olinadi: `renter = booking.renter`, `owner = booking.car.owner`. Boshqa hech kim
xonaga (REST yoki WebSocket) kira olmaydi.
"""
from django.conf import settings
from django.db import models

from apps.common.models import BaseModel
from apps.common.validators import IMAGE_UPLOAD_VALIDATORS


class ChatRoom(BaseModel):
    booking = models.OneToOneField(
        "bookings.Booking", on_delete=models.CASCADE, related_name="chat_room"
    )

    class Meta:
        verbose_name = "Chat xonasi"
        verbose_name_plural = "Chat xonalari"

    def __str__(self) -> str:
        return f"ChatRoom(booking={self.booking_id})"

    @property
    def renter_id(self):
        return self.booking.renter_id

    @property
    def owner_id(self):
        return self.booking.car.owner_id

    def participant_ids(self) -> set:
        """Xonaga kirish huquqiga ega ikki foydalanuvchi ID'si."""
        return {self.renter_id, self.owner_id}

    def peer_for(self, user_id):
        """Berilgan foydalanuvchi uchun ikkinchi ishtirokchi (suhbatdosh)."""
        booking = self.booking
        if booking.renter_id == user_id:
            return booking.car.owner
        return booking.renter


def chat_image_path(instance: "Message", filename: str) -> str:
    return f"chat/{instance.room_id}/{filename}"


class Message(BaseModel):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_messages"
    )
    # Faqat rasm ham yuborilishi mumkin — shuning uchun matn bo'sh bo'lishi mumkin.
    text = models.TextField(blank=True)
    image = models.ImageField(
        null=True, blank=True, upload_to=chat_image_path, validators=IMAGE_UPLOAD_VALIDATORS
    )
    is_read = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Xabar"
        verbose_name_plural = "Xabarlar"
        ordering = ("created_at",)
        indexes = [models.Index(fields=["room", "created_at"])]

    def __str__(self) -> str:
        return f"Message(room={self.room_id}, sender={self.sender_id})"
