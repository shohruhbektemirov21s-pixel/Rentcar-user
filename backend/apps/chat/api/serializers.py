from rest_framework import serializers

from apps.bookings.models import Booking
from apps.chat import services
from apps.chat.models import Message
from apps.common.serializer_fields import ValidatedImageField


class MessagePeerSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    full_name = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)


class RoomCarSerializer(serializers.Serializer):
    brand = serializers.CharField(read_only=True)
    model = serializers.CharField(read_only=True)
    plate_number = serializers.CharField(read_only=True)


class MessageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ("id", "room", "sender", "text", "image_url", "is_read", "created_at")
        read_only_fields = fields

    def get_image_url(self, obj: Message) -> str | None:
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url


class RoomSerializer(serializers.Serializer):
    """Kontrakt Room DTO. `peer` = joriy user BO'LMAGAN ikkinchi ishtirokchi."""

    id = serializers.UUIDField(read_only=True)
    booking = serializers.UUIDField(source="booking_id", read_only=True)
    peer = serializers.SerializerMethodField()
    car = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(read_only=True)

    def _user(self):
        return self.context["request"].user

    def get_peer(self, room):
        peer = room.peer_for(self._user().id)
        return MessagePeerSerializer(peer).data

    def get_car(self, room):
        return RoomCarSerializer(room.booking.car).data

    def get_last_message(self, room):
        # list_rooms_for annotatsiyasi bo'lsa undan foydalanadi (N+1'siz).
        created_at = getattr(room, "last_message_created_at", "__missing__")
        if created_at != "__missing__":
            if created_at is None:
                return None
            return {
                "text": getattr(room, "last_message_text", "") or "",
                "created_at": created_at.isoformat(),
                "sender": str(getattr(room, "last_message_sender_id", None)),
            }
        msg = services.last_message(room)
        if msg is None:
            return None
        return {
            "text": msg.text,
            "created_at": msg.created_at.isoformat(),
            "sender": str(msg.sender_id),
        }

    def get_unread_count(self, room) -> int:
        # list_rooms_for annotatsiyasi bo'lsa undan foydalanadi (N+1'siz).
        annotated = getattr(room, "unread", None)
        if annotated is not None:
            return annotated
        return services.unread_count(room, self._user().id)


class RoomCreateSerializer(serializers.Serializer):
    booking = serializers.PrimaryKeyRelatedField(queryset=Booking.objects.all())


class MessageCreateSerializer(serializers.Serializer):
    text = serializers.CharField(required=False, allow_blank=True, default="")
    image = ValidatedImageField(required=False, allow_null=True)
