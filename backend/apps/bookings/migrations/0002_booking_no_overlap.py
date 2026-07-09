"""DB darajasidagi ikki-band (double-booking) himoyasi.

Bir mashina uchun sanalari kesishadigan ikkita `confirmed`/`active` booking
bo'lishi MUMKIN EMAS — buni Postgres EXCLUDE constraint kafolatlaydi. App
darajasidagi tekshiruv race'ga bardosh bermaydi; bu constraint beradi.

`btree_gist` kengaytmasi kerak, chunki gist indeksda `car_id WITH =` (UUID
tenglik) operatori ishlatiladi. `daterange(..., '[]')` — ikkala chegara ham
inklyuziv (booking start/end kunlari band hisoblanadi).
"""
from django.contrib.postgres.operations import BtreeGistExtension
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("bookings", "0001_initial"),
    ]

    operations = [
        BtreeGistExtension(),
        migrations.RunSQL(
            sql="""
            ALTER TABLE bookings_booking
              ADD CONSTRAINT booking_no_overlap
              EXCLUDE USING gist (
                car_id WITH =,
                daterange(start_date, end_date, '[]') WITH &&
              ) WHERE (status IN ('confirmed', 'active'));
            """,
            reverse_sql="""
            ALTER TABLE bookings_booking
              DROP CONSTRAINT IF EXISTS booking_no_overlap;
            """,
        ),
    ]
