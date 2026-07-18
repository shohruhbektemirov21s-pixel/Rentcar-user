from rest_framework import serializers

from apps.common.serializer_fields import ValidatedImageField
from apps.disputes.models import Dispute, DisputeType


class DisputeSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Dispute
        fields = (
            "id",
            "booking",
            "opened_by",
            "reason",
            "type",
            "image_url",
            "status",
            "resolution",
            "resolved_at",
            "created_at",
        )
        read_only_fields = fields

    def get_image_url(self, obj: Dispute) -> str | None:
        if not obj.image:
            return None
        request = self.context.get("request")
        url = obj.image.url
        return request.build_absolute_uri(url) if request else url


class DisputeCreateSerializer(serializers.Serializer):
    reason = serializers.CharField()
    type = serializers.ChoiceField(
        choices=DisputeType.choices, required=False, default=DisputeType.DEPOSIT
    )
    image = ValidatedImageField(required=False, allow_null=True, default=None)


class DisputeResolveSerializer(serializers.Serializer):
    outcome = serializers.ChoiceField(choices=["release", "capture", "reject"])
    resolution = serializers.CharField(required=False, allow_blank=True, default="")
