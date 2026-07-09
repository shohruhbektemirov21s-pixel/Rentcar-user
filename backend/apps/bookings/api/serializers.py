from decimal import Decimal

from rest_framework import serializers

from apps.bookings.models import Booking
from apps.cars.models import Car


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
