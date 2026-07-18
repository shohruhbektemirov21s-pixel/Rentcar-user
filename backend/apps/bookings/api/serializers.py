from decimal import Decimal

from rest_framework import serializers

from apps.bookings.models import Booking, InspectionPhase, InspectionPhoto
from apps.cars.models import Car
from apps.common.serializer_fields import ValidatedImageField


class BookingCarSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    brand = serializers.CharField(read_only=True)
    model = serializers.CharField(read_only=True)
    plate_number = serializers.CharField(read_only=True)


class PaymentBriefSerializer(serializers.Serializer):
    deposit_status = serializers.CharField(read_only=True)
    deposit_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    deposit_captured = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    rent_status = serializers.CharField(read_only=True)


class BookingSerializer(serializers.ModelSerializer):
    car = BookingCarSerializer(read_only=True)
    payment = PaymentBriefSerializer(read_only=True)
    days = serializers.IntegerField(read_only=True)

    class Meta:
        model = Booking
        fields = (
            "id",
            "renter",
            "car",
            "start_date",
            "end_date",
            "days",
            "total_price",
            "deposit_amount",
            "status",
            "payment",
            "created_at",
        )
        read_only_fields = fields


class BookingCreateSerializer(serializers.Serializer):
    car = serializers.PrimaryKeyRelatedField(queryset=Car.objects.all())
    start_date = serializers.DateField()
    end_date = serializers.DateField()


class IncidentCreateSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=["damage", "fine"])
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0"))
    description = serializers.CharField(required=False, allow_blank=True, default="")


class InspectionPhotoSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = InspectionPhoto
        fields = ("id", "phase", "slot", "image_url", "odometer_km", "uploaded_by", "created_at")
        read_only_fields = fields

    def get_image_url(self, obj: InspectionPhoto) -> str | None:
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url


class InspectionPhotoCreateSerializer(serializers.Serializer):
    phase = serializers.ChoiceField(choices=InspectionPhase.choices)
    slot = serializers.IntegerField(min_value=1, max_value=6)
    image = ValidatedImageField()
    odometer_km = serializers.IntegerField(required=False, allow_null=True, min_value=0)
