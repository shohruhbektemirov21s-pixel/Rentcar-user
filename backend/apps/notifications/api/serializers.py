from rest_framework import serializers

from apps.notifications.models import Platform, PushToken


class PushTokenRegisterSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=255)
    platform = serializers.ChoiceField(
        choices=Platform.choices, default=Platform.ANDROID
    )


class PushTokenUnregisterSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=255)


class PushTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = PushToken
        fields = ("id", "token", "platform", "is_active", "created_at")
        read_only_fields = fields
