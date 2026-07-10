from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.disputes.api.permissions import IsAdminRole
from apps.disputes.services import is_admin
from apps.payments import services
from apps.payments.models import Payout

from .serializers import PayoutSerializer


class PayoutListView(GenericAPIView):
    """GET /api/payouts — owner o'zinikini, admin hammasini ko'radi."""

    serializer_class = PayoutSerializer

    def get_queryset(self):
        queryset = Payout.objects.select_related("booking")
        if is_admin(self.request.user):
            return queryset
        return queryset.filter(owner=self.request.user)

    def get(self, request):
        page = self.paginate_queryset(self.get_queryset())
        serializer = PayoutSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class PayoutMarkPaidView(APIView):
    """POST /api/payouts/{id}/mark-paid — faqat admin, idempotent."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        try:
            payout = Payout.objects.get(pk=pk)
        except Payout.DoesNotExist as exc:
            raise NotFound("Payout topilmadi.") from exc
        payout = services.mark_payout_paid(payout, admin=request.user)
        return Response(PayoutSerializer(payout).data)
