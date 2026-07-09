from rest_framework.generics import RetrieveAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.kyc import services
from apps.kyc.models import KycProfile

from .serializers import KycProfileSerializer


class StartMyIdView(APIView):
    """MyID orqali pasport + prava tekshiruvini boshlaydi."""

    def post(self, request):
        profile = services.start_verification(request.user)
        return Response(KycProfileSerializer(profile).data)


class KycStatusView(RetrieveAPIView):
    """Joriy foydalanuvchining KYC holati."""

    serializer_class = KycProfileSerializer

    def get_object(self):
        profile, _ = KycProfile.objects.get_or_create(user=self.request.user)
        return profile
