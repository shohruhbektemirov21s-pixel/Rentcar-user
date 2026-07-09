from rest_framework import serializers

from apps.kyc.models import KycProfile


class KycProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = KycProfile
        fields = (
            "myid_status",
            "license_verified",
            "passport_no",
            "license_no",
            "verified_at",
        )
        # Maxfiy raqamlarni to'liq qaytarmaymiz — maskalanadi.
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for key in ("passport_no", "license_no"):
            value = data.get(key) or ""
            data[key] = f"***{value[-4:]}" if value else ""
        return data
