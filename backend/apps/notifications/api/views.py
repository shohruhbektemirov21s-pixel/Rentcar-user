from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications import services

from .serializers import (
    PushTokenRegisterSerializer,
    PushTokenSerializer,
    PushTokenUnregisterSerializer,
)


class PushTokenView(APIView):
    """Push token ro'yxatga olish / o'chirish (autentifikatsiyalangan user).

    POST   /api/notifications/push-tokens  {token, platform}  → tokenni bog'laydi
    DELETE /api/notifications/push-tokens  {token}            → tokenni o'chiradi
    """

    def post(self, request):
        serializer = PushTokenRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = services.register_token(user=request.user, **serializer.validated_data)
        return Response(
            PushTokenSerializer(obj).data, status=status.HTTP_201_CREATED
        )

    def delete(self, request):
        serializer = PushTokenUnregisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.deactivate_token(token=serializer.validated_data["token"])
        return Response(status=status.HTTP_204_NO_CONTENT)
