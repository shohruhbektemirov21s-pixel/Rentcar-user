from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.models import Booking
from apps.disputes import services
from apps.disputes.models import Dispute

from .permissions import IsAdminRole
from .serializers import (
    DisputeCreateSerializer,
    DisputeResolveSerializer,
    DisputeSerializer,
)


class OpenDisputeView(APIView):
    """POST /api/bookings/{id}/dispute — ijarachi zalog ushlanishiga e'tiroz."""

    def post(self, request, booking_id):
        booking = self._get_booking(request, booking_id)
        serializer = DisputeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dispute = services.open_dispute(
            booking=booking, user=request.user, **serializer.validated_data
        )
        return Response(
            DisputeSerializer(dispute, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    def _get_booking(self, request, booking_id) -> Booking:
        try:
            return (
                Booking.objects.select_related("car", "payment").get(pk=booking_id)
            )
        except Booking.DoesNotExist as exc:
            raise NotFound("Ijara topilmadi.") from exc


class DisputeListView(GenericAPIView):
    """GET /api/disputes — admin barchasini, user o'zinikini ko'radi."""

    serializer_class = DisputeSerializer

    def get_queryset(self):
        return services.list_disputes_for(self.request.user)

    def get(self, request):
        page = self.paginate_queryset(self.get_queryset())
        serializer = DisputeSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class DisputeDetailView(APIView):
    """GET /api/disputes/{id} — ishtirokchi yoki admin."""

    def get(self, request, pk):
        dispute = self._get(request, pk)
        return Response(DisputeSerializer(dispute).data)

    def _get(self, request, pk) -> Dispute:
        try:
            return services.list_disputes_for(request.user).get(pk=pk)
        except Dispute.DoesNotExist as exc:
            raise NotFound("Nizo topilmadi.") from exc


class DisputeResolveView(APIView):
    """POST /api/disputes/{id}/resolve — faqat admin."""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        try:
            dispute = Dispute.objects.select_related("booking", "booking__payment").get(pk=pk)
        except Dispute.DoesNotExist as exc:
            raise NotFound("Nizo topilmadi.") from exc
        serializer = DisputeResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dispute = services.resolve_dispute(
            dispute=dispute, admin=request.user, **serializer.validated_data
        )
        return Response(DisputeSerializer(dispute).data)
