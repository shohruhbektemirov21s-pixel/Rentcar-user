from rest_framework import serializers

from apps.payments.models import Payout


class PayoutSerializer(serializers.ModelSerializer):
    # Pul — JSON'da string (DRF DecimalField default xatti-harakati).
    class Meta:
        model = Payout
        fields = (
            "id",
            "booking",
            "gross_amount",
            "commission_amount",
            "net_amount",
            "status",
            "paid_at",
            "created_at",
        )
        read_only_fields = fields
