from django.contrib.gis.geos import Point
from rest_framework import serializers

from apps.cars.models import Car, CarBlockedDate, CarPhoto


class CarPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CarPhoto
        fields = ("id", "image", "order")
        read_only_fields = ("id",)


class CarOwnerSerializer(serializers.Serializer):
    # Telefon ATAYLAB yo'q: listing hammaga ochiq, raqam esa faqat ijara
    # ishtirokchilariga tegishli kontakt (aloqa — booking chati orqali).
    id = serializers.UUIDField(read_only=True)
    full_name = serializers.CharField(read_only=True)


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
    # M7.1 — selectors.with_rating annotatsiyasidan (N+1'siz).
    rating_avg = serializers.SerializerMethodField()
    rating_count = serializers.SerializerMethodField()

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
            "km_limit_per_day",
            "fuel_policy",
            "tech_passport_no",
            "lat",
            "lng",
            "latitude",
            "longitude",
            "address",
            "description",
            "status",
            "photos",
            "distance_m",
            "rating_avg",
            "rating_count",
            "created_at",
        )
        read_only_fields = ("id", "owner", "created_at")

    def to_representation(self, instance: Car):
        """Tex-passport raqami — hujjat ma'lumoti: faqat egasining o'ziga qaytariladi."""
        data = super().to_representation(instance)
        request = self.context.get("request")
        if request is None or request.user.id != instance.owner_id:
            data.pop("tech_passport_no", None)
        return data

    def get_latitude(self, obj: Car) -> float | None:
        return obj.location.y if obj.location else None

    def get_longitude(self, obj: Car) -> float | None:
        return obj.location.x if obj.location else None

    def get_distance_m(self, obj: Car) -> float | None:
        distance = getattr(obj, "distance", None)
        return round(distance.m, 1) if distance is not None else None

    def get_rating_avg(self, obj: Car) -> str | None:
        avg = getattr(obj, "rating_avg", None)
        return f"{avg:.1f}" if avg is not None else None

    def get_rating_count(self, obj: Car) -> int:
        return getattr(obj, "rating_count", 0) or 0

    def validate(self, attrs):
        lat = attrs.pop("lat", None)
        lng = attrs.pop("lng", None)
        if lat is not None and lng is not None:
            attrs["location"] = Point(lng, lat, srid=4326)
        elif self.instance is None:
            raise serializers.ValidationError("lat va lng majburiy.")
        return attrs


class CarBlockedDateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CarBlockedDate
        fields = ("id", "start_date", "end_date", "reason", "created_at")
        read_only_fields = ("id", "created_at")
        extra_kwargs = {"reason": {"required": False, "default": ""}}

    def validate(self, attrs):
        if attrs["end_date"] < attrs["start_date"]:
            raise serializers.ValidationError(
                "Tugash sanasi boshlanishdan oldin bo'lolmaydi."
            )
        return attrs
