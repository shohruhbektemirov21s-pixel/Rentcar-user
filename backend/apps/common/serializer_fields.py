"""DRF uchun umumiy maydonlar — media yuklash tekshiruvi bilan."""
from rest_framework import serializers

from apps.common.validators import image_extension_validator, validate_image_size


class ValidatedImageField(serializers.ImageField):
    """Pillow tekshiruviga qo'shimcha hajm (MEDIA_UPLOAD_MAX_MB) va kengaytma cheklovi.

    Rasm yuklaydigan har bir serializer shu maydonni ishlatadi — xato 400 va
    o'zbekcha xabar bilan qaytadi.
    """

    default_error_messages = {
        **serializers.ImageField.default_error_messages,
        "invalid_image": "Yaroqsiz rasm fayli — JPG/PNG/WEBP yuklang.",
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.validators.extend([image_extension_validator, validate_image_size])
