from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.chat import realtime, services

from .serializers import (
    MessageCreateSerializer,
    MessageSerializer,
    RoomCreateSerializer,
    RoomSerializer,
)


class RoomListCreateView(GenericAPIView):
    """GET — foydalanuvchi xonalari; POST — booking uchun xona get-or-create."""

    serializer_class = RoomSerializer

    def get_queryset(self):
        return services.list_rooms_for(self.request.user)

    def get(self, request):
        page = self.paginate_queryset(self.get_queryset())
        serializer = RoomSerializer(page, many=True, context={"request": request})
        return self.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = RoomCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = serializer.validated_data["booking"]
        room, created = services.get_or_create_room(booking=booking, user=request.user)
        data = RoomSerializer(room, context={"request": request}).data
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(data, status=code)


class MessageListCreateView(GenericAPIView):
    """GET — xona xabarlari (eng eski→yangi); POST — xabar yuborish (REST)."""

    serializer_class = MessageSerializer

    def _room(self, request, pk):
        return services.get_room_for(request.user, pk)

    def get(self, request, pk):
        room = self._room(request, pk)
        queryset = room.messages.select_related("sender").all()
        page = self.paginate_queryset(queryset)
        serializer = MessageSerializer(page, many=True, context={"request": request})
        return self.get_paginated_response(serializer.data)

    def post(self, request, pk):
        room = self._room(request, pk)
        serializer = MessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = services.create_message(
            room=room,
            sender=request.user,
            text=serializer.validated_data.get("text", ""),
            image=serializer.validated_data.get("image"),
        )
        data = MessageSerializer(message, context={"request": request}).data
        realtime.broadcast_message(room.id, data)
        return Response(data, status=status.HTTP_201_CREATED)


class RoomReadView(APIView):
    """Boshqa ishtirokchi xabarlarini o'qilgan deb belgilaydi."""

    def post(self, request, pk):
        room = services.get_room_for(request.user, pk)
        updated = services.mark_room_read(room=room, user=request.user)
        if updated:
            realtime.broadcast_read(room.id, request.user.id)
        return Response({"updated": updated})
