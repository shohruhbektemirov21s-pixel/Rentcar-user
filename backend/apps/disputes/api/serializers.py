from rest_framework import serializers

from apps.disputes.models import Dispute


class DisputeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dispute
        fields = (
            "id",
            "booking",
            "opened_by",
            "reason",
            "status",
            "resolution",
            "resolved_at",
            "created_at",
        )
        read_only_fields = fields


class DisputeCreateSerializer(serializers.Serializer):
    reason = serializers.CharField()


class DisputeResolveSerializer(serializers.Serializer):
    outcome = serializers.ChoiceField(choices=["release", "capture", "reject"])
    resolution = serializers.CharField(required=False, allow_blank=True, default="")
