from django.db.models import Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.bookings import services
from apps.bookings.models import Booking

from .serializers import (
    BookingCreateSerializer,
    BookingSerializer,
    IncidentCreateSerializer,
    InspectionPhotoCreateSerializer,
    InspectionPhotoSerializer,
)


class BookingViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    """Ijara oqimi: yaratish → confirm → start → (incident) → return / cancel.

    Foydalanuvchi faqat o'zi ishtirok etgan (renter yoki mashina egasi)
    ijaralarni ko'radi. Holat o'tishlari service qatlamida tekshiriladi.
    """

    serializer_class = BookingSerializer

    def get_queryset(self):
        user = self.request.user
        return (
            Booking.objects.filter(Q(renter=user) | Q(car__owner=user))
            .select_related("car", "renter", "payment")
            .order_by("-created_at")
        )

    def create(self, request, *args, **kwargs):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = services.create_booking(renter=request.user, **serializer.validated_data)
        return Response(
            BookingSerializer(booking).data, status=status.HTTP_201_CREATED
        )

    # --- Holat o'tishlari ---------------------------------------------------
    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        return self._transition(services.confirm_booking)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._transition(services.start_booking)

    @action(detail=True, methods=["post"], url_path="return", url_name="return")
    def do_return(self, request, pk=None):
        return self._transition(services.return_booking)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._transition(services.cancel_booking)

    @action(detail=True, methods=["post"])
    def incident(self, request, pk=None):
        booking = self.get_object()
        serializer = IncidentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.add_incident(booking, by_user=request.user, **serializer.validated_data)
        booking.refresh_from_db()
        return Response(BookingSerializer(booking).data)

    # --- Ko'rik rasmlari (M7.2) ----------------------------------------------
    @action(
        detail=True,
        methods=["get", "post"],
        url_path="inspection-photos",
        parser_classes=[MultiPartParser, FormParser],
    )
    def inspection_photos(self, request, pk=None):
        booking = self.get_object()  # ishtirokchi bo'lmasa → 404 (scope)
        if request.method == "GET":
            photos = booking.inspection_photos.all()[:12]  # 2 faza × 6 slot
            serializer = InspectionPhotoSerializer(
                photos, many=True, context={"request": request}
            )
            return Response(serializer.data)

        serializer = InspectionPhotoCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        photo, created = services.add_inspection_photo(
            booking, by_user=request.user, **serializer.validated_data
        )
        return Response(
            InspectionPhotoSerializer(photo, context={"request": request}).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def _transition(self, service_fn):
        booking = self.get_object()
        booking = service_fn(booking, by_user=self.request.user)
        return Response(BookingSerializer(booking).data)

    def get_object(self) -> Booking:
        try:
            return self.get_queryset().get(pk=self.kwargs["pk"])
        except Booking.DoesNotExist as exc:
            raise NotFound("Ijara topilmadi.") from exc
