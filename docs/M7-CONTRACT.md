# M7 Ishlab chiqish kontrakti (Trust & Marketplace + Xarita)

> Bu hujjat — M7 uchun **yagona haqiqat manbai (ground truth)**. Backend va
> mobil bir xil kontraktga qat'iy amal qiladi. Manba: `docs/AUDIT-KAMCHILIKLAR.md`
> A5 model qarzi + trust design spec (2026-07-09) + 🔴 #1 xarita.

Konventsiyalar (M4–M6 kontrakti bilan bir xil, unga sodiq qoling):
- Backend: `apps/<name>/` ichida `models.py`, `services.py`, `api/`
  (serializers, views, urls), `admin.py`, `tests.py`, kerak bo'lsa `factories.py`.
  Modellar `BaseModel` (UUID PK + timestamp). Xatolar `DomainError` yoki `code=`
  bilan; yagona javob `{"error":{"code","message","details"}}`.
- Pul = DRF `DecimalField` → JSON'da **string**. Endpointlar **trailing-slash'siz**.
- Mobil: TS strict, `@/` alias, react-query hook'lari `features/`, ekranlar
  `screens/`, matn `lib/i18n.ts` (uz), rang/masofa `lib/theme.ts`,
  `mobile/CLAUDE.md`dagi barcha qoidalar (emoji ikonlar, StyleSheet, named export).
- Izohlar o'zbekcha. **git commit QILINMAYDI** (lead qiladi).

---

## M7.1 — Review (ikki tomonlama reyting)

### Model — yangi `apps/reviews`
```
Review (BaseModel)
 ├─ booking   FK → bookings.Booking (related_name="reviews")
 ├─ author    FK → User (related_name="reviews_written")
 ├─ target    FK → User (related_name="reviews_received")
 ├─ rating    PositiveSmallIntegerField (1–5, validators)
 ├─ text      TextField(blank=True)
 └─ Meta: UniqueConstraint(booking, author) — bir booking'ga bir sharh/muallif
```

### Qoidalar (`services.py`)
- Faqat booking `completed` bo'lganda ochiladi; faqat ishtirokchi (renter yoki
  car.owner) yoza oladi; `target` = ikkinchi ishtirokchi (avtomatik, kiritilmaydi).
- Takror yozish → `DomainError` (`already_reviewed`, 409).
- `rating` 1–5 dan tashqarida → validatsiya xatosi (400).

### REST
| Metod | URL | Kim | Tavsif |
|-------|-----|-----|--------|
| POST | `/api/bookings/{id}/reviews` | ishtirokchi | `{"rating": 5, "text": "…"}` → 201 |
| GET | `/api/cars/{id}/reviews` | hamma (auth) | Mashina owner'iga yozilgan sharhlar EMAS — shu MASHINA bookinglari bo'yicha sharhlar, `Paginated<Review>` |

**Review DTO:** `{id, booking, author: {id, full_name}, rating, text, created_at}`.

### Car DTO kengaytmasi
`GET /api/cars` va `/api/cars/{id}` javobiga annotate orqali (N+1'siz):
- `rating_avg`: string|null (masalan `"4.7"`, 1 kasr; sharh bo'lmasa null)
- `rating_count`: int

Agregat shu mashina bookinglari bo'yicha **renter → owner** yo'nalishidagi
sharhlar EMAS — shu mashina bookinglariga yozilgan BARCHA sharhlar o'rtachasi
emas, faqat **renterlar yozgan** (author=renter) sharhlar (mashina sifatini
o'lchaydi). Aniq filtr: `reviews__author=F("booking__renter")` ma'nosida —
implementatsiyada `Review.objects.filter(booking__car=car, author_id=F("booking__renter_id"))`.

---

## M7.2 — InspectionPhoto (topshirish/qaytarish dalillari)

### Model — `apps/bookings` ichida
```
InspectionPhoto (BaseModel)
 ├─ booking   FK → Booking (related_name="inspection_photos")
 ├─ uploaded_by FK → User
 ├─ phase     "pre" | "post"
 ├─ slot      PositiveSmallIntegerField (1–6: old, orqa, chap, o'ng, salon, odometr)
 ├─ image     ImageField(upload_to="inspections/<booking_id>/")
 ├─ odometer_km PositiveIntegerField(null=True, blank=True)
 └─ Meta: UniqueConstraint(booking, phase, slot)
```

### Qoidalar
- `pre` faza: booking `confirmed` bo'lganda (mashina topshirilishidan oldin).
- `post` faza: booking `active` bo'lganda (qaytarish paytida).
- Faqat ishtirokchi yuklaydi. Bir xil (phase, slot) qayta yuklansa —
  **almashtiriladi** (eski rasm o'chirilib yangisi yoziladi, 200).
- Slot 1–6 dan tashqarida → 400.

### REST
| Metod | URL | Tavsif |
|-------|-----|--------|
| POST | `/api/bookings/{id}/inspection-photos` | multipart: `phase, slot, image, odometer_km?` → 201 (yangi) / 200 (almashtirildi) |
| GET | `/api/bookings/{id}/inspection-photos` | Ishtirokchiga ro'yxat (paginatsiz, maks 12) |

**DTO:** `{id, phase, slot, image_url, odometer_km, uploaded_by, created_at}`.

---

## M7.3 — Payout (owner'ga pul oqimi)

### Model — `apps/payments` ichida
```
Payout (BaseModel)
 ├─ booking     OneToOne → Booking (related_name="payout")
 ├─ owner       FK → User (related_name="payouts")
 ├─ gross_amount    Decimal  ← booking.total_price (rent)
 ├─ commission_amount Decimal ← gross * PLATFORM_COMMISSION_RATE
 ├─ net_amount  Decimal  ← gross - commission
 ├─ status      pending | paid
 ├─ paid_at     DateTimeField(null)
 └─ paid_by     FK → User (null, admin)
```

### Qoidalar
- `return_booking` COMPLETED qilganda **avtomatik** yaratiladi (idempotent —
  OneToOne + get_or_create). Sozlama: `PLATFORM_COMMISSION_RATE` (env, default
  `0.15`, `Decimal`).
- Admin `mark-paid` qiladi: status paid, paid_at, paid_by. Takror → idempotent
  (o'zgarishsiz 200).
- Payout — **ichki hisob-kitob yozuvi** (haqiqiy bank o'tkazmasi shartnomadan
  keyin; provider chaqiruvi YO'Q — bu ataylab).

### REST
| Metod | URL | Kim | Tavsif |
|-------|-----|-----|--------|
| GET | `/api/payouts` | owner o'ziniki / admin hammasi | `Paginated<Payout>` |
| POST | `/api/payouts/{id}/mark-paid` | **admin** | To'landi deb belgilash |

**DTO:** `{id, booking, gross_amount, commission_amount, net_amount, status, paid_at, created_at}` (pul — string).

---

## M7.4 — Dispute kengaytmasi (type + photo)

`apps/disputes` migratsiya:
- `type`: `deposit`(default) | `damage` | `service` | `other` — TextChoices.
- `image`: ImageField(null=True, blank=True, upload_to="disputes/<booking_id>/") — dalil.

`POST /api/bookings/{id}/dispute` body: `{"reason": "…", "type": "deposit"?}` +
ixtiyoriy multipart `image`. DTO'ga `type`, `image_url` qo'shiladi.
Mavjud testlar buzilmasligi shart (type default bilan).

---

## M7.5 — Car kengaytmasi + band sanalar

### Yangi maydonlar (`apps/cars`, migratsiya)
- `km_limit_per_day`: PositiveIntegerField(null=True, blank=True) — null = cheksiz.
- `fuel_policy`: `full_to_full`(default) | `same_level` — TextChoices.
- `tech_passport_no`: CharField(max_length=20, blank=True).

Car DTO'ga uchchalasi qo'shiladi; owner create/update'da qabul qilinadi.

### CarBlockedDate — yangi model (`apps/cars`)
```
CarBlockedDate (BaseModel)
 ├─ car        FK → Car (related_name="blocked_dates")
 ├─ start_date DateField
 ├─ end_date   DateField  (start <= end, validatsiya)
 └─ reason     CharField(blank=True)
```
- Owner qo'shadi/o'chiradi: `POST /api/cars/{id}/blocked-dates`
  (`{start_date, end_date, reason?}` → 201), `GET` ro'yxat,
  `DELETE /api/cars/{id}/blocked-dates/{bd_id}` → 204. Faqat owner (boshqa → 404).
- **create_booking va confirm_booking overlap tekshiruviga qo'shiladi:**
  so'ralgan [start, end] birorta blocked oraliq bilan kesishsa →
  `BookingConflict` (mavjud xato kodi bilan).

---

## M7.6 — 24h auto-cancel (Celery beat)

`apps/bookings/tasks.py::auto_cancel_stale_bookings`:
- `PENDING` va `created_at < now - BOOKING_AUTO_CANCEL_HOURS` (env, default 24)
  bo'lgan bookinglarni `cancelled` qiladi — **mavjud `cancel_booking` servis
  mantig'idan foydalanmaydi** (u user talab qiladi); alohida tizim-yo'li:
  status guard bilan atomic update, keyin renter'ga push
  (`notify_user`: "Ijara bekor qilindi", data type=booking).
- PENDING'da zalog hold YO'Q (hold faqat confirm'da) — release kerak emas,
  lekin himoya uchun deposit_status tekshirilsin (NONE bo'lishi shart, aks holda log warning).
- `CELERY_BEAT_SCHEDULE`ga `auto-cancel-stale-bookings` (har 3600s, env bilan).
- Test: eski pending bekor bo'ladi; yangi pending / confirmed tegilmaydi.

---

## M7.7 — Mobil: Xarita (audit 🔴 #1)

- Kutubxona: **`react-native-maps`** (`npx expo install react-native-maps`) —
  Expo Go SDK 52'da ishlaydi (Android=Google Maps, iOS=Apple Maps). Yandex MapKit
  EMAS (custom dev-client talab qiladi — keyingi bosqich; qaror ataylab).
- `HomeScreen`: header'da ro'yxat↔xarita toggle (emoji: 🗺️ / 📃, `Pressable`).
  Default — ro'yxat (mavjud xatti-harakat o'zgarmaydi).
- Xarita rejimi: `MapView` + har mashina uchun `Marker` (custom view —
  narx-badge: `formatSom(price_per_day)`, surface fon, border). Marker bosilsa →
  `CarDetail`.
- `initialRegion`: user coords (useLocation) yoki Toshkent fallback
  (41.311, 69.2797), delta ~0.08.
- Dark uslub: `lib/mapStyle.ts` — Google dark style JSON (palette ranglariga
  yaqin). iOS Apple Maps'da style qo'llanmaydi — normal.
- Android standalone build uchun API kalit `app.json`ga **kiritilmaydi** hozir
  (Expo Go'da shart emas); `android.config.googleMaps.apiKey` TODO izoh sifatida
  hujjatlashtiriladi.
- i18n: `t.home.mapView`, `t.home.listView` va kerakli matnlar.
- Sof mantiq testi: region/marker hisoblovchi yordamchi bo'lsa (`lib/` ga chiqarilsa) test yoziladi.

## M7.8 — Mobil: M7 UI

- `api/types.ts`: Car += `rating_avg: string|null`, `rating_count: number`,
  `km_limit_per_day: number|null`, `fuel_policy: 'full_to_full'|'same_level'`,
  `tech_passport_no: string`. Yangi: `Review`, `InspectionPhoto`, `Payout`,
  `Dispute.type`.
- `api/reviews.ts` + `api/` kengaytmalar (payouts, inspection) + `features/*/queries.ts`.
- **CarDetail:** sarlavha ostida ⭐ `rating_avg (rating_count)` badge; pastda
  "Sharhlar" bo'limi (birinchi sahifa, har biri: yulduzlar, matn, sana).
  km_limit / fuel_policy / deposit ma'lumot qatorlari.
- **BookingDetail:**
  - `completed` + hali sharh yozilmagan → "Baho berish" tugma → modal
    (1–5 yulduz Pressable qatori + matn) → POST.
  - `confirmed` → "Topshirish rasmlari (pre)" bo'limi; `active` → "Qaytarish
    rasmlari (post)". 6 slot grid (2×3), bo'sh slot → image-picker (mavjud
    multipart naqsh: CarForm rasm yuklashdagi kabi), to'la slot → rasm ko'rinadi.
  - Dispute modal'ga type tanlovi (4 chip).
- **CarForm (owner):** km_limit (raqam, ixtiyoriy), fuel_policy (2 chip),
  tech_passport_no (matn), band sanalar boshqaruvi SHART EMAS bu bosqichda
  (backend tayyor; UI keyin).
- **Profile:** owner uchun "To'lovlarim" qatori → `PayoutsScreen`
  (ro'yxat: booking, net_amount, status badge).
- Hammasi i18n orqali; pul `formatSom`; status ranglar `status.ts` naqshida.

---

## Testlar / tekshiruvlar (majburiy, halol hisobot)

### Lokal cheklov (o'zgarmagan)
PostGIS lokalda yo'q → DB-pytest faqat CI'da. Lokalda MAJBURIY:
`ruff check .` · `manage.py check` · `makemigrations --check --dry-run` ·
`pytest --collect-only` (env: `SECRET_KEY=dev DEBUG=True
DATABASE_URL=postgis://u:p@localhost:5432/rentcar`, venv: `backend/.venv`).

### Backend testlar (yozilsin, CI'da ishlaydi)
- Review: faqat completed'da; begona 404/403; takror 409; rating chegara;
  car DTO'da rating_avg/count to'g'ri (2 sharh → o'rtacha).
- InspectionPhoto: faza-status mosligi (pre faqat confirmed, post faqat active);
  slot almashtirish (qayta yuklash count oshirmaydi); begona yuklolmaydi.
- Payout: return_booking'da avtomatik + idempotent; komissiya arifmetikasi
  (Decimal, 0.15); owner faqat o'zinikini ko'radi; mark-paid admin-only + idempotent.
- CarBlockedDate: owner CRUD; begona 404; blocked oraliq bilan kesishgan
  create_booking/confirm → conflict; kesishmagan → o'tadi.
- Auto-cancel: eski pending → cancelled + push (FakePushProvider.outbox);
  yangi pending/confirmed tegilmaydi.
- Dispute type/image: default type bilan mavjud oqim buziladi.

### Mobil tekshiruvlar (lokalda HAQIQATAN ishlaydi)
`npm run typecheck` (0) · `npm run lint` (0) · `npm test` (hammasi pass) ·
`npx expo export --platform android` (bundle OK, keyin `dist/` o'chirilsin).

## Yetkazib berish formati
Har agent yakunda QISQA hisobot: fayllar ro'yxati, bajarilgan tekshiruvlar +
ANIQ natija (buyruq + exit holati), qolgan ma'lum kamchiliklar. Halol bo'ling —
ishlamagan narsani "ishladi" demang. Git commit QILMANG.
