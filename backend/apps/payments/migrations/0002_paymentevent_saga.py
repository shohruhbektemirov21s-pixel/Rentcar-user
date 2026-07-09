"""PaymentEvent'ga saga/outbox maydonlari: status + idempotency_key (A2)."""
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("payments", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="paymentevent",
            name="status",
            field=models.CharField(
                choices=[
                    ("pending", "Kutilmoqda"),
                    ("confirmed", "Tasdiqlangan"),
                    ("failed", "Xato"),
                ],
                default="confirmed",
                max_length=16,
            ),
        ),
        migrations.AddField(
            model_name="paymentevent",
            name="idempotency_key",
            field=models.CharField(blank=True, max_length=128, null=True, unique=True),
        ),
        migrations.AddIndex(
            model_name="paymentevent",
            index=models.Index(
                fields=["status", "created_at"], name="payments_pa_status_51dbf6_idx"
            ),
        ),
    ]
