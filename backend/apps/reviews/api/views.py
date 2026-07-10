from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.models import Booking
from apps.reviews import services

from .serializers import ReviewCreateSerializer, ReviewSerializer


class CreateReviewView(APIView):
    """POST /api/bookings/{id}/reviews — ishtirokchi sharh qoldiradi."""

    def post(self, request, booking_id):
        booking = self._get_booking(request, booking_id)
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = services.create_review(
            booking=booking, author=request.user, **serializer.validated_data
        )
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)

    def _get_booking(self, request, booking_id) -> Booking:
        # Begona resurs → 404 (info-leak konvensiyasi): faqat ishtirokchi ko'radi.
        try:
            return (
                Booking.objects.select_related("car")
                .filter(Q(renter=request.user) | Q(car__owner=request.user))
                .get(pk=booking_id)
            )
        except Booking.DoesNotExist as exc:
            raise NotFound("Ijara topilmadi.") from exc


class CarReviewListView(GenericAPIView):
    """GET /api/cars/{id}/reviews — mashina bo'yicha sharhlar (paginatsiya bilan)."""

    serializer_class = ReviewSerializer

    def get(self, request, car_id):
        page = self.paginate_queryset(services.car_reviews(car_id))
        serializer = ReviewSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
