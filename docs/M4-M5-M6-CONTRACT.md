# M4–M6 Ishlab chiqish kontrakti (Chat · Dispute · Polish)

> Bu hujjat — M4/M5/M6 uchun **yagona haqiqat manbai (ground truth)**. Backend
> va mobil bir xil kontraktga qat'iy amal qiladi. Barcha agentlar shuni o'qiydi.

Konventsiyalar (mavjud kodga sodiq qoling):
- Backend: `apps/<name>/` ichida `models.py`, `services.py` (biznes-mantiq), `api/`
  (serializers, views, urls), `admin.py`, `tests.py`. Modellar `BaseModel`
  (UUID PK + timestamp). Xatolar `DomainError` (409) yoki `code=` bilan; yagona
  javob `{"error":{"code","message","details"}}`.
- Pul = DRF `DecimalField` → JSON'da **string**. Endpointlar **trailing-slash'siz**.
- Mobil: TS strict, `@/` alias, react-query hook'lari `features/`, ekranlar
  `screens/`, matn `lib/i18n.ts` (uz), rang/masofa `lib/theme.ts`.

---

## M4 — Chat (Django Channels + WebSocket)

### Modellar — yangi `apps/chat`
```
ChatRoom (BaseModel)
 ├─ booking      OneToOne → bookings.Booking (related_name="chat_room")
 └─ (ishtirokchilar booking'dan olinadi: renter = booking.renter,
                                          owner  = booking.car.owner)

Message (BaseModel)
 ├─ room      FK → ChatRoom (related_name="messages")
 ├─ sender    FK → User
 ├─ text      TextField (blank=True — faqat rasm bo'lishi mumkin)
 ├─ image     ImageField(null=True, blank=True, upload_to="chat/<room_id>/")
 ├─ is_read   Bool (default False)
 └─ Meta.ordering = ("created_at",)
```
Xona faqat `booking` ishtirokchilariga (renter yoki car.owner) ochiq.

### REST endpointlar (`/api/chat/...`)
| Metod | URL | Tavsif | Javob |
|-------|-----|--------|-------|
| GET | `/api/chat/rooms` | Joriy user ishtirok etgan xonalar | `Paginated<Room>` |
| POST | `/api/chat/rooms` | Booking uchun xona **get-or-create** (`{"booking": "<uuid>"}`) | `Room` (201/200) |
| GET | `/api/chat/rooms/{id}/messages` | Xabarlar (eng eski→yangi) | `Paginated<Message>` |
| POST | `/api/chat/rooms/{id}/messages` | Xabar yuborish (REST) `{"text": "..."}` | `Message` (201) |
| POST | `/api/chat/rooms/{id}/read` | Boshqalar xabarlarini o'qilgan deb belgilash | `{"updated": <int>}` |

**Room DTO:**
```json
{
  "id": "uuid",
  "booking": "uuid",
  "peer": { "id": "uuid", "full_name": "…", "phone": "+998…" },
  "car": { "brand": "…", "model": "…", "plate_number": "…" },
  "last_message": { "text": "…", "created_at": "ISO", "sender": "uuid" } | null,
  "unread_count": 0,
  "created_at": "ISO"
}
```
`peer` = joriy foydalanuvchi BO'LMAGAN ikkinchi ishtirokchi.

**Message DTO:**
```json
{ "id":"uuid","room":"uuid","sender":"uuid","text":"…",
  "image_url": "http://…"|null, "is_read": false, "created_at":"ISO" }
```

### WebSocket
- URL: `ws(s)://<host>/ws/chat/{room_id}/?token=<ACCESS_JWT>`
  (RN'da WS header qo'yib bo'lmaydi — JWT **query param**da).
- Auth: maxsus Channels middleware `token`ni tekshiradi (simplejwt), user'ni
  scope'ga qo'yadi; ishtirokchi bo'lmasa `close(code=4401)`.
- Klient→server: `{"text": "salom"}`
- Server→klient (guruhga):
  - yangi xabar: `{"type":"message","message": <Message DTO>}`
  - o'qildi: `{"type":"read","by":"<user_id>"}`
- WS orqali kelgan xabar ham DB'ga saqlanadi (REST bilan bir xil `services`).

### Backend ishlar
- `apps/chat` app'ini `LOCAL_APPS`ga qo'shish.
- `config/asgi.py`: `ProtocolTypeRouter` + `AuthMiddlewareStack`/JWT middleware +
  `URLRouter(chat.routing.websocket_urlpatterns)`. `daphne`ni
  `INSTALLED_APPS`ga (channels ishlashi uchun) — yoki `channels` yetarli.
- `config/settings/test.py`: `CHANNEL_LAYERS` → `InMemoryChannelLayer`
  (test Redis talab qilmasin).
- Xona yaratish: booking `confirmed` bo'lganda avtomatik yoki POST orqali.

### Mobil ishlar
- `api/chat.ts` (REST) + `features/chat/useChatSocket.ts` (WebSocket hook:
  ulanadi, `token`ni SecureStore'dan oladi, qayta-ulanish, xabar oqimi).
- Ekranlar: `screens/chat/ChatRoomsScreen.tsx` (xonalar ro'yxati),
  `screens/chat/ChatScreen.tsx` (xabarlar + kiritish). Navigatsiyaga ulang;
  Booking detali va Tabs'dan kirish. Yangi "Xabarlar" tab yoki Booking'dan tugma.

---

## M5 — Incident + Dispute (nizolarni hal qilish)

Incident allaqachon bor (M3). M5 = **Dispute** (ijarachi zalog ushlanishiga
e'tiroz bildiradi → admin hal qiladi).

### Model — yangi `apps/disputes`
```
Dispute (BaseModel)
 ├─ booking     FK → Booking (related_name="disputes")
 ├─ opened_by   FK → User
 ├─ reason      TextField
 ├─ status      pending | resolved_release | resolved_capture | rejected
 ├─ resolution  TextField(blank=True)   ← admin izohi
 ├─ resolved_by FK → User (null, admin)
 └─ resolved_at DateTimeField(null)
```

### Oqim / qoidalar (`apps/disputes/services.py`)
- Ijarachi `dispute` ocha oladi faqat: booking `completed` VA payment
  `deposit_status == captured` (ya'ni zalogdan ushlangan) bo'lsa, va shu booking
  ishtirokchisi bo'lsa. Bir bookingga bir vaqtda bitta `pending` dispute.
- Admin hal qiladi:
  - `resolved_release`: zalog ijarachiga **qaytariladi** (agar hali imkoni
    bo'lsa — payments.services orqali kompensatsiya/qayd; idempotent, audit).
  - `resolved_capture`: ushlangani to'g'ri → o'zgarishsiz.
  - `rejected`: e'tiroz asossiz.
- Har hal qilishda `resolved_by`, `resolved_at`, `resolution` yoziladi.

### REST (`/api/...`)
| Metod | URL | Kim | Tavsif |
|-------|-----|-----|--------|
| POST | `/api/bookings/{id}/dispute` | renter | Dispute ochish `{"reason":"…"}` |
| GET | `/api/disputes` | ishtirokchi/admin | Ro'yxat (admin — barchasi, user — o'ziniki) |
| GET | `/api/disputes/{id}` | ishtirokchi/admin | Bitta dispute |
| POST | `/api/disputes/{id}/resolve` | **admin** | `{"outcome":"release|capture|reject","resolution":"…"}` |

**Dispute DTO:** `{id, booking, opened_by, reason, status, resolution,
resolved_at, created_at}`.

Admin moderatsiya `admin.py`da ham (Django admin) qulay ko'rinishda.

### Mobil
- `api/disputes.ts` + `features/disputes/queries.ts`.
- BookingDetail'da: agar `deposit_status==captured` va renter bo'lsa —
  "E'tiroz bildirish" tugmasi → reason modal. Dispute holatini ko'rsatish.

---

## M6 — Polish + Release (sifat va yakun)

- **Backend:** yangi modellar uchun `admin.py`, migratsiyalar
  (`makemigrations`), health/readiness, throttle qayta ko'rib chiqish, `docs/`
  yangilash, `README` M4–M6 holatini yangilash. Xavfsizlik: WS auth, IDOR
  (faqat ishtirokchi), imzo/rate-limit.
- **Mobil:** chat/dispute UI silliqlash, xato/bo'sh holatlar, qayta-ulanish,
  offline xabar, `README` (mobile) yangilash, versiya.
- **Har ikki tomon:** i18n to'liq, hard-code matn yo'q, izohlar o'zbekcha.

---

## Testlar (senior QA — 10+ yil darajasi)

### Muhim lokal cheklov
Bu mashinada **PostGIS DB yo'q** (docker/podman yo'q, `mod_spatialite` yo'q,
sudo yo'q). Shuning uchun DB-ga bog'liq **pytest lokalda ISHLAMAYDI** — ular
CI'da (`postgis/postgis:16-3.4`) bajariladi. Lokalda quyidagilar MAJBURIY va
ishlashi shart:
- `ruff check .`
- `python manage.py check` (env: `SECRET_KEY`, `DEBUG=True`,
  `DATABASE_URL=postgis://u:p@localhost:5432/rentcar`)
- `python manage.py makemigrations --check --dry-run`
- `pytest --collect-only` (testlar importi/strukturasi xatosiz yig'ilsin)

### Backend testlar (yozilsin, CI'da ishlaydi)
- **Chat:** xona get-or-create; faqat ishtirokchi kira oladi (403/404 begona);
  xabar yaratish (REST); `read` unread'ni nolga tushiradi; `unread_count` to'g'ri;
  WS: `WebsocketCommunicator` bilan token-auth (to'g'ri/noto'g'ri token),
  xabar yuborilsa guruhga yetadi va DB'ga saqlanadi. `test.py` da
  `InMemoryChannelLayer`.
- **Dispute:** faqat `captured` + `completed`da ochiladi (aks holda xato);
  takror `pending` bloklanadi; begona user ocholmaydi; admin `resolve`
  har uch outcome; non-admin `resolve` 403; `release` zalogni qaytaradi
  (payment holati). Idempotentlik.
- Mavjud uslub: `@pytest.mark.django_db`, `auth_client`/`api_client`/`user`
  fixture'lari (conftest.py), factory'lar (`UserFactory`, `CarFactory`).
  Yangi factory kerak bo'lsa qo'shing.

### Mobil testlar (lokalda HAQIQATAN ishlaydi)
- `jest` + `@testing-library/react-native` yoki sof-birlik testlar.
- Kamida sof-logika: `lib/format` (money/phone/distance/date),
  `lib/status` (booking/car/deposit meta, actions), `lib/dates`,
  WS xabar parslash (`useChatSocket` reducer/parser sof qismi).
- `npm run typecheck`, `npm run lint`, `npx expo export --platform android`
  — hammasi 0 xato bilan o'tsin.

---

## Yetkazib berish formati
Har agent yakunda QISQA hisobot qaytaradi: nima qilindi (fayllar ro'yxati),
qaysi tekshiruvlar bajarildi va NATIJASI (aniq buyruq + exit holati), qolgan
ma'lum kamchiliklar. Halol bo'ling — ishlamagan narsani "ishladi" demang.
