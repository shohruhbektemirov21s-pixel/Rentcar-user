from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts import services

from .serializers import RequestOtpSerializer, UserSerializer, VerifyOtpSerializer


class RequestOtpView(APIView):
    """SMS orqali tasdiqlash kodini yuboradi (rate-limit: 5/min per IP)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        serializer = RequestOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        debug_code = services.request_otp(serializer.validated_data["phone"])
        body = {"detail": "Kod yuborildi."}
        if debug_code is not None:
            body["debug_code"] = debug_code  # faqat DEBUG rejimida
        return Response(body, status=status.HTTP_200_OK)


class VerifyOtpView(APIView):
    """Kodni tasdiqlaydi va JWT (access + refresh) qaytaradi."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp"

    def post(self, request):
        serializer = VerifyOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, tokens = services.verify_otp(**serializer.validated_data)
        return Response({**tokens, "user": UserSerializer(user).data})


class LogoutView(APIView):
    """Refresh tokenni qora ro'yxatga qo'yadi — chiqishda uni bekor qiladi.

    (BLACKLIST_AFTER_ROTATION yoqilgan; bu endpoint qurilma yo'qolganda yoki
    chiqishda tokenni darhol o'chirish imkonini beradi.)
    """

    def post(self, request):
        token = request.data.get("refresh")
        if not token:
            return Response(
                {"detail": "refresh token kerak."}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            RefreshToken(token).blacklist()
        except TokenError:
            return Response(
                {"detail": "Token yaroqsiz."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """Joriy foydalanuvchi profilini o'qish / yangilash (full_name)."""

    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user
