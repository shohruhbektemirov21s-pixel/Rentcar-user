"""Media yuklash uchun umumiy validatorlar (barcha ImageField'lar shu yerdan oladi).

Ikki qatlamda ishlaydi:
- model: ImageField(validators=[...]) — admin/forma/full_clean himoyasi;
- API: apps.common.serializer_fields.ValidatedImageField — toza 400 xato.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

#: Qabul qilinadigan rasm kengaytmalari (Pillow tekshiruvi ImageField'da alohida bor).
ALLOWED_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]


def validate_image_size(value) -> None:
    """Rasm hajmi settings.MEDIA_UPLOAD_MAX_MB (default 5 MB) dan oshmasin."""
    max_mb = getattr(settings, "MEDIA_UPLOAD_MAX_MB", 5)
    if value.size > max_mb * 1024 * 1024:
        raise ValidationError(
            f"Rasm hajmi {max_mb} MB dan oshmasligi kerak.", code="image_too_large"
        )


#: Kengaytma bo'yicha cheklov — model migratsiyalarida deconstruct bo'ladi.
image_extension_validator = FileExtensionValidator(
    allowed_extensions=ALLOWED_IMAGE_EXTENSIONS,
    message="Faqat JPG, PNG yoki WEBP formatdagi rasm qabul qilinadi.",
)

#: Model ImageField'lariga bitta ro'yxat bo'lib qo'shiladi.
IMAGE_UPLOAD_VALIDATORS = [image_extension_validator, validate_image_size]
