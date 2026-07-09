from django.contrib.gis.geos import Point
from rest_framework import serializers

from apps.cars.models import Car, CarPhoto


class CarPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CarPhoto
        fields = ("id", "image", "order")
        read_only_fields = ("id",)


class CarOwnerSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    full_name = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)


class CarSerializer(serializers.ModelSerializer):
    # Mobil API uchun geometriya oddiy lat/lng sifatida.
    lat = serializers.FloatField(write_only=True)
    lng = serializers.FloatField(write_only=True)
    latitude = serializers.SerializerMethodField()
    longitude = serializers.SerializerMethodField()

    owner = CarOwnerSerializer(read_only=True)
    photos = CarPhotoSerializer(many=True, read_only=True)
    effective_deposit = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    distance_m = serializers.SerializerMethodField()

    class Meta:
        model = Car
        fields = (
            "id",
            "owner",
            "brand",
            "model",
            "year",
            "plate_number",
            "price_per_day",
            "deposit_amount",
            "effective_deposit",
            "lat",
            "lng",
            "latitude",
            "longitude",
            "address",
            "description",
            "status",
            "photos",
            "distance_m",
            "created_at",
        )
        read_only_fields = ("id", "owner", "created_at")

    def get_latitude(self, obj: Car) -> float | None:
        return obj.location.y if obj.location else None

    def get_longitude(self, obj: Car) -> float | None:
        return obj.location.x if obj.location else None

    def get_distance_m(self, obj: Car) -> float | None:
        distance = getattr(obj, "distance", None)
        return round(distance.m, 1) if distance is not None else None

    def validate(self, attrs):
        lat = attrs.pop("lat", None)
        lng = attrs.pop("lng", None)
        if lat is not None and lng is not None:
            attrs["location"] = Point(lng, lat, srid=4326)
        elif self.instance is None:
            raise serializers.ValidationError("lat va lng majburiy.")
        return attrs
