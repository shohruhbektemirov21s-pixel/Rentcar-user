# RentCar 🚗

**Mashina ijaraga oluvchilar uchun mobil ilova (iOS + Android)** — zalog (deposit) tizimi, MyID orqali shaxs va haydovchilik guvohnomasini tekshirish, Yandex xarita, real-time chat va qidiruv bilan.

> Bu hujjat loyihaning **texnik arxitekturasi** va **ishlab chiqish rejasi**dir. Kod yozishdan oldin har bir a'zo shuni o'qishi shart.

---

## 1. Loyiha haqida (Product Overview)

RentCar — foydalanuvchi ilova orqali mashina ijaraga oladi. Asosiy g'oya:

- Foydalanuvchi ro'yxatdan o'tadi (telefon raqami + SMS).
- **MyID** orqali pasport va **haydovchilik guvohnomasi (prava)** tekshiriladi — pravasi yo'q odam ijara ololmaydi.
- Xaritadan (Yandex) yaqindagi bo'sh mashinalarni ko'radi, rasmlarini ko'radi, qidiradi.
- Ijara oldidan **zalog (deposit)** to'lov tizimida bloklanadi.
- Mashina qaytarilganda: zarar yo'q + jarima yo'q bo'lsa → zalog qaytariladi. Aks holda → zalogdan ushlab qolinadi.
- Egasi bilan **real-time chat**da gaplashadi.

### Rollar (Roles)
| Rol | Tavsif |
|-----|--------|
| **Renter** (ijarachi) | Mashina qidiradi, ijaraga oladi, to'laydi, chatlashadi |
| **Owner / Operator** | Mashina qo'yadi, ijarani tasdiqlaydi, zarar/jarima kiritadi |
| **Admin** | Moderatsiya, nizolar (dispute), foydalanuvchilarni boshqarish |

---

## 2. Texnologiyalar (Tech Stack)

Stack loyihada **allaqachon tanlangan** (CI + `.gitignore` asosida) va biz shunga sodiq qolamiz:

| Qatlam | Texnologiya | Sabab |
|--------|-------------|-------|
| **Mobil ilova** | **React Native + Expo** (TypeScript) | Bitta kod bazasi → iOS + Android. Eski modellar (iOS 13+, Android 7+) qo'llab-quvvatlanadi |
| **Backend API** | **Python + Django + Django REST Framework** | Tez, xavfsiz, admin panel tayyor, katta ekotizim |
| **Ma'lumotlar bazasi** | **PostgreSQL 16 + PostGIS** | Geolokatsiya qidiruvi ("yaqinimdagi mashinalar") uchun ideal |
| **Real-time chat** | **Django Channels + WebSocket + Redis** | Chat va push signalari |
| **Fon vazifalari** | **Celery + Redis** | SMS, to'lov tekshiruvi, bildirishnomalar |
| **Fayl/rasm saqlash** | **S3-mos xotira** (MinIO / AWS S3) | Mashina rasmlari, chat rasmlari |
| **Xarita** | **Yandex MapKit SDK** (mobil) + Yandex Geocoder API | Mashina joylashuvi va manzil |
| **Autentifikatsiya** | Telefon + SMS (JWT tokenlar) | O'zbekistonga mos |
| **Push bildirishnoma** | **Firebase Cloud Messaging (FCM)** + Expo Push | Chat va ijara xabarlari |

### Tashqi integratsiyalar (Third-party)
| Servis | Nima uchun | Holat |
|--------|-----------|-------|
| **MyID** | Pasport + prava tekshiruvi (KYC) | Rasmiy shartnoma kerak |
| **Payme / Click / Uzum** | To'lov + zalog bloklash (hold) | Merchant hisob kerak |
| **Eskiz.uz / Play Mobile** | SMS tasdiqlash kodi | API kalit kerak |
| **Yandex** | Xarita + geocoding | API kalit kerak |

---

## 3. Tizim arxitekturasi (System Architecture)

```
┌──────────────────────────────────────────────────────────────┐
│                      MOBIL ILOVA (Expo)                        │
│   React Native · TypeScript · Yandex MapKit · WebSocket        │
└───────────────┬───────────────────────────┬──────────────────┘
                │ REST (HTTPS)               │ WebSocket (WSS)
                ▼                            ▼
        ┌───────────────┐          ┌──────────────────┐
        │  Django REST  │          │ Django Channels  │
        │   API (DRF)   │          │  (real-time chat)│
        └───────┬───────┘          └────────┬─────────┘
                │                           │
        ┌───────┴──────────┬────────────────┴──────┐
        ▼                  ▼                        ▼
 ┌────────────┐    ┌──────────────┐         ┌─────────────┐
 │ PostgreSQL │    │    Redis     │         │  S3 / MinIO │
 │  + PostGIS │    │ (cache+queue │         │  (rasmlar)  │
 │            │    │  + channels) │         │             │
 └────────────┘    └──────┬───────┘         └─────────────┘
                          │
                   ┌──────┴──────┐
                   │   Celery    │  ← SMS, to'lov, push, KYC
                   └──────┬──────┘
                          │
     ┌────────────┬───────┴────┬───────────┬────────────┐
     ▼            ▼            ▼            ▼            ▼
  ┌──────┐   ┌────────┐   ┌────────┐   ┌────────┐   ┌────────┐
  │ MyID │   │Payme/  │   │ Eskiz  │   │ Yandex │   │  FCM   │
  │ KYC  │   │Click   │   │  SMS   │   │  Maps  │   │ Push   │
  └──────┘   └────────┘   └────────┘   └────────┘   └────────┘
```

---

## 4. Papka strukturasi (Monorepo)

```
rentcar/
├── backend/                    # Django backend
│   ├── config/                 # settings, urls, asgi/wsgi
│   │   ├── settings/           # base.py, dev.py, prod.py
│   │   ├── asgi.py             # ASGI (Channels uchun)
│   │   └── urls.py
│   ├── apps/
│   │   ├── accounts/           # foydalanuvchi, telefon-auth, rollar
│   │   ├── kyc/                # MyID, pasport, prava tekshiruvi
│   │   ├── cars/               # mashina, rasm, joylashuv, qidiruv
│   │   ├── bookings/           # ijara, holatlar (state machine)
│   │   ├── payments/           # to'lov, zalog (deposit hold/capture)
│   │   ├── incidents/          # zarar, jarima → zalogdan ushlash
│   │   ├── chat/               # WebSocket, xabarlar
│   │   └── notifications/      # push, SMS
│   ├── manage.py
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── pytest.ini
│
├── mobile/                     # React Native (Expo) ilova
│   ├── src/
│   │   ├── api/                # backend bilan aloqa (axios/react-query)
│   │   ├── screens/            # ekranlar (auth, home, car, chat...)
│   │   ├── components/         # qayta ishlatiladigan UI
│   │   ├── navigation/         # react-navigation
│   │   ├── store/              # holat (zustand/redux)
│   │   ├── features/
│   │   │   ├── map/            # Yandex MapKit
│   │   │   ├── chat/           # WebSocket chat
│   │   │   └── booking/        # ijara oqimi
│   │   └── lib/                # utils, i18n, theme
│   ├── app.json
│   └── package.json
│
├── docs/                       # arxitektura, API, ADR hujjatlari
├── docker-compose.yml          # postgres + redis + minio (dev)
├── .github/workflows/ci.yml    # CI (mavjud)
└── README.md
```

---

## 5. Ma'lumotlar modeli (Data Model)

Asosiy jadvallar va bog'lanishlar:

```
User (accounts)
 ├─ phone, full_name, role, is_verified
 ├─ 1───1 KycProfile
 │        └─ passport_no, license_no, license_verified, myid_status
 ├─ 1───n Car          (owner sifatida)
 ├─ 1───n Booking      (renter sifatida)
 └─ 1───n Message

Car (cars)
 ├─ owner (FK User)
 ├─ brand, model, year, plate_number, price_per_day, deposit_amount
 ├─ location (PointField / PostGIS), address
 ├─ status: available | rented | maintenance | hidden
 └─ 1───n CarPhoto

Booking (bookings)
 ├─ renter (FK User), car (FK Car)
 ├─ start_date, end_date, total_price, deposit_amount
 ├─ status: pending → confirmed → active → returned → completed / cancelled
 └─ 1───1 Payment · 1───n Incident

Payment (payments)
 ├─ booking (FK)
 ├─ provider: payme | click | uzum
 ├─ rent_amount, deposit_amount
 ├─ deposit_status: held | captured | released   ← ZALOG holati
 └─ transaction_id, status

Incident (incidents)              ← zarar / jarima
 ├─ booking (FK), type: damage | fine
 ├─ amount, description, photos
 └─ deducted_from_deposit: bool

ChatRoom (chat)
 ├─ booking (FK), participants (renter, owner)
 └─ 1───n Message
        └─ sender, text, image_url, created_at, is_read
```

---

## 6. Muhim biznes oqimlari (Key Flows)

### 6.1. Zalog (Deposit) hayotiy davri — LOYIHANING YURAGI
```
1. Ijara tasdiqlanadi
2. Payment → deposit_status = HELD  (to'lov tizimida bloklanadi, hisobdan yechilmaydi)
3. Mashina ishlatiladi
4. Qaytarish paytida Owner tekshiradi:
      ├─ Zarar YO'Q + jarima YO'Q → deposit_status = RELEASED (qaytariladi ✅)
      └─ Zarar BOR yoki jarima BOR:
             ├─ Incident yaratiladi (summa + rasm dalil)
             ├─ deposit_status = CAPTURED (ushlab qolinadi ❌)
             └─ Nizo bo'lsa → Admin dispute
```
> **Muhim:** Zalogni "bloklash" (hold/authorization) va "yechib olish" (capture) faqat to'lov provayderi (Payme/Click) qo'llasa ishlaydi. Shartnoma bosqichida buni aniqlash SHART.

### 6.2. Ro'yxatdan o'tish + KYC (prava tekshiruvi)
```
Telefon → SMS kod (Eskiz) → JWT token → MyID (pasport + prava) → is_verified = true
```
Faqat `is_verified=true` va `license_verified=true` foydalanuvchi ijara ola oladi.

### 6.3. Qidiruv + xarita
```
Foydalanuvchi lokatsiyasi → PostGIS "ST_DWithin" → yaqindagi bo'sh mashinalar →
xaritada marker + ro'yxat → filtr (narx, marka, sana) → mashina sahifasi (rasm, telefon, chat)
```

---

## 7. API (asosiy endpointlar)

```
POST   /api/auth/request-otp        # telefonga SMS kod
POST   /api/auth/verify-otp         # kodni tasdiqlash → JWT
POST   /api/kyc/myid/start          # MyID tekshiruvini boshlash
GET    /api/kyc/status              # prava/pasport holati

GET    /api/cars?lat=&lng=&radius=  # yaqindagi mashinalar (geo qidiruv)
GET    /api/cars/{id}               # mashina + rasmlar + telefon
POST   /api/cars                    # (owner) mashina qo'shish

POST   /api/bookings                # ijara yaratish
POST   /api/bookings/{id}/confirm   # tasdiqlash + zalog hold
POST   /api/bookings/{id}/return    # qaytarish
POST   /api/bookings/{id}/incident  # zarar/jarima kiritish → deposit capture

GET    /api/chat/rooms              # chat xonalari
WS     /ws/chat/{room_id}/          # real-time xabar (WebSocket)
```

---

## 8. Xavfsizlik (Security)

- **JWT** access + refresh tokenlar; SMS OTP brute-force himoyasi (rate limit).
- Zalog/to'lov operatsiyalari **idempotent** va **audit log** bilan.
- Provayder webhook'lari **imzo (signature) bilan tekshiriladi**.
- Shaxsiy ma'lumotlar (pasport, prava) shifrlangan holda saqlanadi, faqat MyID orqali.
- `HTTPS/WSS` majburiy; maxfiy kalitlar `.env`da (repoga tushmaydi).

---

## 9. Ishlab chiqish bosqichlari (Roadmap)

| Bosqich | Mazmun | Natija |
|---------|--------|--------|
| **M0 — Poydevor** | Monorepo, Docker (pg+redis+minio), CI, auth skeleton | Ishlaydigan bo'sh loyiha |
| **M1 — Auth + KYC** | Telefon/SMS, JWT, MyID + prava tekshiruvi | Foydalanuvchi tasdiqlanadi |
| **M2 — Mashinalar** | Mashina CRUD, rasm yuklash, xarita + qidiruv | Mashinalarni ko'rish |
| **M3 — Ijara + Zalog** | Booking state machine, Payme/Click, deposit hold/capture | To'liq ijara oqimi |
| **M4 — Chat** ✅ | Django Channels WebSocket (`apps/chat`), JWT query-param auth, REST + WS xabar oqimi | Real-time chat |
| **M5 — Incident + Dispute** ✅ | Zarar/jarima (M3), zalog nizosi (`apps/disputes`), admin moderatsiya (release/capture/reject) | Nizolarni hal qilish |
| **M6 — Polish + Release** ✅ | Migratsiyalar, admin panellar, WS xavfsizlik (faqat ishtirokchi → 4401), to'liq i18n, README yangilash | Reliz tayyorligi |
| **M7 — Trust & Marketplace + Xarita + Push** ✅ | Review/reyting, InspectionPhoto (6-slot pre/post), Payout (komissiya 15%), CarBlockedDate, Dispute type/photo, 24h auto-cancel, xarita (react-native-maps), push (Expo) | Ishonch arxitekturasi |

> **M4–M6 holati (2026-07):** backend `apps/chat` (ChatRoom/Message, consumer,
> `JWTAuthMiddleware`, `ProtocolTypeRouter`) va `apps/disputes` (Dispute + admin
> resolve) qurildi; mobil chat (WebSocket hook, "Xabarlar" tab, suhbat ekrani)
> va dispute UI (Booking detalida) qo'shildi. Batafsil: `docs/M4-M5-M6-CONTRACT.md`.
>
> **M7 holati (2026-07-10):** to'liq qurildi va mustaqil QA'dan o'tdi (batafsil:
> `docs/M7-CONTRACT.md`). Backend 154 test (CI'da bajariladi), mobil 85 test
> (lokalda o'tadi). **Halol cheklovlar:** xarita hozircha `react-native-maps`
> (Expo Go'da ishlaydi; Yandex MapKit dev-client bosqichiga qoldirildi); push
> olish uchun `expo-dev-client` build + EAS projectId kerak; real Payme/MyID
> hali shartnoma kutmoqda (Open Questions §11).

---

## 10. Lokal ishga tushirish (Getting Started)

```bash
# 1. Infratuzilma (postgres + redis + minio)
docker compose up -d

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # SECRET_KEY/DATABASE_URL shu yerdan o'qiladi
python manage.py migrate
python manage.py runserver    # oddiy REST uchun; WebSocket ham kerak bo'lsa:
# daphne -b 0.0.0.0 -p 8000 config.asgi:application

# 3. Fon vazifalari — reconcile (to'lov saga) va 24h auto-cancel SHU YERDA
#    bajariladi; worker+beat ishlamasa bu davriy tasklar UMUMAN ishlamaydi.
#    (Dev'da oddiy tasklar eager/sinxron; davriy tasklar uchun ikkalasini
#    ishga tushirib, .env da CELERY_TASK_ALWAYS_EAGER=0 qiling.)
celery -A config worker -l info    # alohida terminal
celery -A config beat -l info      # alohida terminal

# 4. Mobil ilova
cd mobile
npm install
npx expo start
```

**Muqobil — to'liq stack konteynerda** (API + worker + beat, alohida terminal shart emas):

```bash
docker compose --profile app up -d --build
```

---

## 11. Hal qilinishi kerak bo'lgan savollar (Open Questions)

Loyihani boshlashdan oldin biznes tomondan aniqlik kerak:

1. **To'lov tizimi:** Payme, Click yoki Uzum — qaysi biri? Zalog "hold/capture"ni qo'llaydimi?
2. **MyID:** Rasmiy shartnoma bormi yoki jarayon boshlanganmi?
3. **Zalog summasi:** Har bir mashinaga qo'lda belgilanadimi yoki avtomatik (narxning %) mi?
4. **Jarima:** Jarima ma'lumoti qo'lda kiritiladimi yoki tashqi bazadan (masalan, YHXBB) olinadimi?
5. **Til/Region:** Faqat O'zbekiston va o'zbek tilimi yoki ko'p tilli?

---

*Ushbu hujjat loyiha rivojlanishi bilan yangilanib boriladi. Har bir katta arxitektura qarori `docs/adr/` papkasida ADR sifatida yoziladi.*
