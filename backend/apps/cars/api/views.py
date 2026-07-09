from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from apps.cars import selectors
from apps.cars.models import Car, CarPhoto

from .permissions import IsOwnerOrReadOnly
from .serializers import CarPhotoSerializer, CarSerializer


class CarViewSet(viewsets.ModelViewSet):
    """Mashina CRUD + geo-qidiruv.

    - GET /api/cars                       → bo'sh mashinalar
    - GET /api/cars?lat=&lng=&radius=     → yaqindagi mashinalar (masofa bo'yicha)
    - POST /api/cars                      → (auth) mashina qo'shish, owner = joriy user
    - PATCH/DELETE /api/cars/{id}         → faqat egasi
    - POST /api/cars/{id}/photos          → (egasi) rasm yuklash
    """

    serializer_class = CarSerializer
    permission_classes = [IsOwnerOrReadOnly]

    def get_queryset(self):
        params = self.request.query_params
        if self.action == "list" and "lat" in params and "lng" in params:
            try:
                return selectors.search_nearby(
                    lat=float(params["lat"]),
                    lng=float(params["lng"]),
                    radius_km=float(params.get("radius", 5)),
                    brand=params.get("brand"),
                    price_min=_as_float(params.get("price_min")),
                    price_max=_as_float(params.get("price_max")),
                )
            except (TypeError, ValueError) as exc:
                raise ValidationError("lat/lng/radius son bo'lishi kerak.") from exc
        if self.action in ("retrieve", "update", "partial_update", "destroy"):
            # Egasi o'z mashinasini har qanday statusda ko'ra/tahrirlay olishi uchun.
            return Car.objects.select_related("owner").prefetch_related("photos")
        return selectors.available_cars()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=["get"])
    def mine(self, request):
        """Joriy foydalanuvchi (owner) o'z mashinalari — barcha statusda."""
        queryset = selectors.owner_cars(request.user.id)
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page if page is not None else queryset, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(
        detail=True,
        methods=["post"],
        parser_classes=[MultiPartParser, FormParser],
    )
    def photos(self, request, pk=None):
        car = self.get_object()  # IsOwnerOrReadOnly egalikni tekshiradi
        serializer = CarPhotoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(car=car)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @photos.mapping.delete
    def delete_photo(self, request, pk=None):
        car = self.get_object()
        photo_id = request.query_params.get("photo_id")
        CarPhoto.objects.filter(car=car, id=photo_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def _as_float(value: str | None) -> float | None:
    return float(value) if value not in (None, "") else None
