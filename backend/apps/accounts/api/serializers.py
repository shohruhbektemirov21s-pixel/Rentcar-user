from rest_framework import serializers

from apps.accounts.models import User, uz_phone_validator


class RequestOtpSerializer(serializers.Serializer):
    phone = serializers.CharField(validators=[uz_phone_validator])


class VerifyOtpSerializer(serializers.Serializer):
    phone = serializers.CharField(validators=[uz_phone_validator])
    code = serializers.RegexField(r"^\d{6}$", help_text="6 xonali SMS kod")


class UserSerializer(serializers.ModelSerializer):
    can_rent = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "phone",
            "full_name",
            "role",
            "is_verified",
            "can_rent",
            "created_at",
        )
        read_only_fields = ("id", "phone", "role", "is_verified", "can_rent", "created_at")
