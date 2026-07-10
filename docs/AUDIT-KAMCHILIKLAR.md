# RentCar — Loyiha Auditi va Kamchiliklar Ro'yxati

> **Sana:** 2026-07-09
> **Ko'rib chiqildi:** backend (Django/DRF), mobile (React Native/Expo), CI, docs
> **Umumiy hukm:** Muhandislik sifati yuqori (9/10), biznesga tayyorlik past (4/10).
> Muammo kodda emas — tashqi shartnomalar va ikkita yirik funksiya (xarita, push) yetishmasligida.

---

## Baholash jadvali

| Soha | Holat | Baho |
|------|-------|------|
| Arxitektura (model→service→view) | Toza, namunaviy | ✅ 9/10 |
| Zalog/to'lov mantig'i | Idempotent, atomic, audit-log | ✅ 9/10 |
| Xavfsizlik (OTP, JWT, throttle) | Puxta | ✅ 8/10 |
| Test qamrovi (backend) | ~1000 qator | ✅ 8/10 |
| CI | ruff + migrations + pytest | ✅ 8/10 |
| **Xarita (mobil)** | react-native-maps bilan qurildi (Yandex MapKit dev-client bosqichida) | 🟢 8/10 |
| **Push-bildirishnoma** | Backend + mobil ulandi (dev-client kutmoqda) | 🟢 7/10 |
| **Real to'lov (Payme/Click)** | Stub, `raise` qiladi | 🔴 2/10 |
| **Real KYC (MyID)** | Stub, `raise` qiladi | 🔴 2/10 |
| **Versiya nazorati (git)** | Init qilinmagan | 🔴 0/10 |
| Hujjat vs reallik mosligi | Status "bo'yalgan" | 🟡 5/10 |

---

## 🔴 YUQORI XAVF — release'gacha bloklaydi

### 1. Xarita — ✅ QURILDI (2026-07-10, M7.7)
- **Ko'rsatma:** README bosh funksiyasi — "xaritadan yaqindagi bo'sh mashinalarni ko'radi".
- **Bajarildi:** `react-native-maps@1.18` (Expo Go SDK 52'da ishlaydi — Yandex MapKit
  custom dev-client talab qilgani uchun ATAYLAB keyinga qoldirildi). `HomeScreen`da
  ro'yxat↔xarita toggle, narx-badge markerlar (`formatSom`), marker→CarDetail,
  Toshkent fallback region, dark map style (token ranglar), sof mantiq
  `lib/mapRegion.ts` (8 unit test). QA tomonidan kontrakt-band tekshirilgan.
- **Qoldi:** real qurilmada vizual ko'rik; standalone Android build uchun
  `android.config.googleMaps.apiKey` (HomeScreen'da TODO bilan hujjatlangan);
  Yandex MapKit'ga o'tish — dev-client bosqichi.

### 2. Push-bildirishnoma (FCM / Expo Push) — ✅ ULANDI (2026-07-10)
- **Ko'rsatma:** README §2 — chat va ijara xabarlari uchun push va'da qilingan.
- **Bajarildi (backend):** `apps/notifications` — `PushToken` modeli + migratsiya,
  `push/` provayder abstraksiyasi (SMS bilan bir xil naqsh: `base`/`fake`/`expo`,
  `PUSH_BACKEND` orqali almashadi), `services.notify_user()` (commit'dan keyin,
  `transaction.on_commit`), `send_push` Celery task (backoff + `DeviceNotRegistered` →
  token o'chirish), REST `POST/DELETE /api/notifications/push-tokens`, admin.
  Hodisalar ulandi: chat yangi xabar → peer'ga push; booking confirm/return/cancel.
  9 ta test (`apps/notifications/tests.py`, CI'da) — register/idempotency/owner-transfer/
  invalid-token/fan-out.
- **Bajarildi (mobil):** `expo-notifications` + `expo-device`, `lib/push.ts` (token olish),
  `api/notifications.ts`, `usePushNotifications` hook (sessiya bilan sinxron register/
  unregister + tap → deep-link), `resolvePushRoute` sof funksiyasi (unit test).
  Tekshiruv: `typecheck`/`lint`/`jest` (58 test) yashil, `expo export --platform android`
  muvaffaqiyatli bundle.
- **Qoldi (dev-client kutmoqda):** haqiqiy push OLISH uchun `expo-dev-client` build va
  EAS `projectId` kerak (Expo Go SDK 52 remote push'ni bermaydi). Kod tayyor; faqat
  `extra.eas.projectId` to'ldirilib, dev-client build qilinishi kutilmoqda.

### 3. Real to'lov integratsiyasi ishlamaydi (Payme/Click/Uzum)
- **Reallik:** `apps/payments/providers/payme.py` — barcha metodlar `raise PaymentError("...hali ulanmagan")`.
- **Izoh:** Bu **ataylab** qilingan to'g'ri qaror (shartnoma kutilmoqda), lekin natija: **haqiqiy pul aylanmaydi → ishga tushirib bo'lmaydi.**
- **Bog'liqlik:** README §11 Open Question #1 — qaysi provider tanlanishi hal qilinmagan.

### 4. Real KYC (MyID) ishlamaydi
- **Reallik:** `apps/kyc/providers/myid.py` — `verify()` ichida `TODO(M1)` + `raise KycError("...shartnoma kutilmoqda")`.
- **Ta'sir:** Haqiqiy prava/pasport tekshiruvi yo'q → biznes qoidasi ("pravasi yo'q ijara ololmaydi") amalda ishlamaydi.

### 5. Loyiha git ostida EMAS
- **Reallik:** `.github/workflows/ci.yml` va `.gitignore` yozilgan, lekin `git init` qilinmagan (`git log` → "no git").
- **Ta'sir:** Tarix yo'q, branch yo'q, CI ishga tushadigan repo yo'q. Bitta `rm -rf` = butun loyiha yo'qoladi.
- **Yechim:** Bugun — `git init` + birinchi commit + remote push.

---

## 🟡 O'RTA XAVF — status "bo'yalgan", farazlar tekshirilmagan

### 6. Roadmap'da status inflatsiyasi
- **Muammo:** README §9'da M3 "✅ To'liq ijara oqimi", M4–M6 "✅" deb belgilangan. Aslida oqim faqat `FakeProvider` bilan ishlaydi.
- **Ta'sir:** Investor/mijozga bu jadval ko'rsatilsa — noto'g'ri tasavvur ("tayyor" ≠ "haqiqiy pul bilan tayyor").
- **Yechim:** M3'ga "⚠️ real to'lov kutilmoqda", ✅ larni "backend tayyor / xarita+push qoldi" deb aniqlashtirish.

### 7. Payme "hold/capture" farazi tasdiqlanmagan
- **Muammo:** Butun zalog mantig'i (`hold_deposit`/`settle_deposit`) provider hold/capture'ni qo'llashiga qurilgan.
- **Xavf:** README §6.1 o'zi ogohlantiradi — Payme buni qo'llamasligi mumkin. Qo'llamasa → zalog mantig'i qayta yoziladi.
- **Yechim:** 1 hafta ichida hamkordan yozma tasdiq olish.

### 8. 5 ta Open Question hali ochiq (README §11)
1. To'lov tizimi: Payme/Click/Uzum — qaysi biri? Hold/capture bormi?
2. MyID: rasmiy shartnoma bormi?
3. Zalog summasi: qo'lda belgilanadimi yoki avtomatik (%)?
4. Jarima: qo'lda kiritiladimi yoki tashqi bazadan (YHXBB)?
5. Til/Region: faqat o'zbekmi yoki ko'p tilli?

> Bularsiz M1/M3 aslida "tugallanmagan".

### 9. Lokal test cheklovi
- PostGIS lokal muhitda yo'q → testlar faqat CI'da ishlaydi (xotira eslatmasi).
- **Ta'sir:** Bitta CI pipeline'ga bog'liqlik; dasturchi lokalda tez tekshira olmaydi.
- **Yechim:** `docker compose` bilan lokal PostGIS + `pytest` hujjatida qadamma-qadam ko'rsatma.

---

## 🟢 KICHIK / TOZALASH ishlari

- **README §4 xayoliy papkalar sanaydi** (`features/map/`) — mavjud bo'lmagan struktura hujjatda. Tozalash kerak.
- **README §10** "To'liq skelet hali yaratilmagan" deydi — endi yaratilgan, matn eskirgan.
- **Webhook imzo-tekshiruvi** hozir faqat skelet — real provider ulanganda yozilishi kerak (README §8 va'da qiladi).
- **Notifications app'da migration yo'q** (faqat SMS servis) — push qo'shilsa model + migration kerak bo'ladi.

---

## 🏛️ ARXITEKTURA TOPILMALARI (A1–A5) — senior backend/mobil uchun

> Bu bo'lim "nima yo'q"ni emas, **"bori qanday sinadi"ni** ko'rsatadi. PM auditi ko'zga
> ko'rinadigan bo'shliqlarni topadi; quyidagilar faqat kodni o'qib topiladi va aynan
> real integratsiya (Payme/Eskiz) ulanganda **production'da portlaydi**. Fake provider
> bilan hech biri bilinmaydi — shuning uchun testlar yashil, xavf esa saqlanib qoladi.

### A1 — 🔴 Tashqi HTTP chaqiruv DB-lock ichida (eng kritik)

**Dalil:** `apps/payments/services.py` — `hold_deposit`, `settle_deposit`, `charge_rent`:

```python
@transaction.atomic
def hold_deposit(payment: Payment) -> Payment:
    payment = Payment.objects.select_for_update().get(pk=payment.pk)   # ← qator LOCK olindi
    ...
    result = get_payment_provider().authorize_deposit(...)            # ← tarmoq: 200ms–5s
    payment.save(...)                                                  # ← lock shu paytgacha ushlanadi
```

**Nega xavfli:** `select_for_update` qatorni tranzaksiya oxirigacha bloklaydi. Tashqi HTTP
chaqiruv shu blok ichida — demak **DB qatori + connection pool slotı butun tarmoq round-trip
davomida band**. Real Payme sekin javob bersa (yoki timeout'ga ketsa), o'sha booking'ga
tegishli har bir so'rov navbatga tiziladi, pool tugaydi, API muzlaydi. Bu klassik
"chatting with a stranger while holding the lock" anti-patterni.

**Yechim (pattern):** tashqi chaqiruvni tranzaksiyadan tashqariga chiqarish — avval provider,
keyin qisqa atomic'da faqat DB yozuvi:

```python
def hold_deposit(payment: Payment) -> Payment:
    # 1) Tez, locksiz tekshiruv (idempotentlik)
    if payment.deposit_status != DepositStatus.NONE:
        return payment
    # 2) Tashqi chaqiruv — HECH QANDAY lock ushlamasdan
    result = get_payment_provider().authorize_deposit(
        reference=str(payment.booking_id), amount=payment.deposit_amount,
        idempotency_key=f"hold:{payment.booking_id}",   # ← A2 uchun ham kerak
    )
    # 3) Qisqa atomic — faqat DB, tarmoq yo'q
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.deposit_status != DepositStatus.NONE:   # double-check (race)
            return payment
        payment.deposit_status = DepositStatus.HELD
        payment.hold_txn_id = result.transaction_id
        payment.save(update_fields=[...])
        _record(payment, "authorize", result, payment.deposit_amount)
    return payment
```

---

### A2 — 🔴 Dual-write: pul va DB ajralib qolishi (money-critical)

**Muammo:** Provider chaqiruvi muvaffaqiyatli, lekin keyingi `save()`/commit yiqilsa
(deploy, OOM, connection drop) → **provayderda pul bloklangan, DB'da esa yozuv yo'q** =
"orphaned hold". Idempotentlik buni yopmaydi, chunki DB `deposit_status` hali `NONE`da qoladi
va tizim keyingi safar yana `authorize` qiladi → **ikkilangan hold**.

**Nega jiddiy:** bu buxgalteriya va mijoz ishonchi masalasi. Bir marta mijoz kartasidan ikki
marta zalog bloklansa — bu app'ning o'limi.

**Yechim (3 qatlam):**
1. **Idempotency-key** har provider chaqiruvida (`hold:{booking_id}`) — provider tomonda
   takrorni bloklaydi.
2. **Transactional outbox** yoki **reconciliation job** — Celery task har N daqiqada
   provider holati bilan DB'ni solishtiradi (`PaymentEvent` allaqachon audit uchun bor —
   asos yaxshi).
3. Provider javobini **yozib qo'yish**ni chaqiruvdan oldin `PENDING` yozuv sifatida
   boshlash (saga boshlanishi), keyin `CONFIRMED`ga o'tkazish.

> Eslatma: `PaymentEvent` modeli allaqachon mavjud — outbox/saga uchun poydevor tayyor,
> faqat reconciliation loop yozilmagan.

---

### A3 — 🟠 Sinxron SMS OTP so'rov yo'lida (Celery bor, ishlatilmagan)

**Dalil:** `apps/accounts/services.py` — `request_otp`:

```python
get_sms_provider().send(SmsMessage(phone=phone, text=f"...{code}"))   # ← inline, bloklaydi
```

**Nega xavfli:** real Eskiz gateway 1–3s javob beradi. Har OTP so'rovi shuncha vaqt HTTP
worker'ni ushlaydi. Login — eng ko'p urladigan endpoint; gateway sekinlashsa, butun auth
oqimi tiqiladi. Bundan tashqari gateway 500 qaytarsa — OTP allaqachon DB'da yaratilgan,
lekin foydalanuvchi kod olmagan.

**Yechim:** `notifications`'ni Celery task qilish (`send_sms.delay(...)`). Loyihada Celery
to'liq sozlangan (`config/celery.py`, `CELERY_TASK_ACKS_LATE`), lekin **bironta ham task
yo'q** — bu backend hali sync rejimda ekanining belgisi.

---

### A4 — 🟠 Kuzatuvchanlik (observability) nol

**Yo'q:** Sentry (error tracking), structured/JSON logging, request-id correlation,
metrics (Prometheus), health-check endpoint (`/healthz`, `/readyz`).

**Nega jiddiy:** money + KYC loyihada production'da xato yuz berganda — qaysi booking,
qaysi provider javobi, qaysi foydalanuvchi ekanini **ko'r-ko'rona** qidirasiz. Payment
divergensiyasi (A2) yuz bersa, uni **sezmaysiz ham**. Bu Tier-3 (beta)ga o'tishning
majburiy sharti.

**Minimal to'plam:** `sentry-sdk` (Django + Celery integ.), `django-structlog`,
`/healthz` (DB+Redis ping), Payment operatsiyalariga `logger.info` audit satri.

---

### A5 — ✅ YOPILDI (2026-07-10, M7 — `docs/M7-CONTRACT.md`)

Trust design spec talab qilgan modellar qurildi va QA'dan o'tdi:

| Kerak model / maydon | Nima uchun | Holat |
|----------------------|-----------|-------|
| `InspectionPhoto` (pre/post 6 slot + odometer) | Zarar dalili, dispute asosi | ✅ `apps/bookings` + mobil 6-slot grid |
| `Review` (renter↔owner reyting) | Ishonch arxitekturasi | ✅ `apps/reviews` + Car `rating_avg/count` + mobil UI |
| `Payout` (owner'ga pul chiqishi) | Marketplace pul oqimi | ✅ `apps/payments.Payout` (komissiya 15%, avtomatik, idempotent) + PayoutsScreen |
| `Dispute.type` + `photo` | Nizo turini ajratish | ✅ type (4 xil) + image; mobil type-chiplar |
| 24h auto-cancel taymer | Tasdiqlanmagan booking'ni bo'shatish | ✅ `bookings/tasks.py` + Celery beat (har soat) |
| `Car`: km_limit / fuel / blocked_dates / tech_passport | Real ijara shartlari | ✅ 3 maydon + `CarBlockedDate` (booking overlap-guardga ulangan) |

Eslatma: `Payout` — ichki hisob-kitob yozuvi; haqiqiy bank o'tkazmasi to'lov
shartnomasidan keyin ulanadi (ataylab).

---

### 📱 Mobil eslatma (RN/Expo — Flutter emas)

> Loyiha **React Native + Expo** (`mobile/`), Flutter emas. Senior mobil muhandis uchun
> muhim nuqtalar:
> - **Xarita (A yo'q):** `HomeScreen` faqat `FlatList`. Yandex MapKit uchun Expo'da
>   **custom dev-client** (`expo-dev-client` + config plugin) kerak — Expo Go bunga
>   yaramaydi. Bu 1–2 kunlik sozlash ishi, rejaga kiritilsin.
> - **WebSocket reconnect:** `features/chat/useChatSocket.ts` — real tarmoqda uzilish +
>   exponential backoff reconnect + offline navbat borligini tekshiring (chat ishonch
>   nuqtasi).
> - **Optimistic update:** booking/dispute mutatsiyalarida `react-query` optimistic
>   update + rollback — hozir server-javobga qarab turibdi (sekin UX).
> - **Push:** `expo-notifications` + FCM (Android) / APNs (iOS) tokenlarini backend'ga
>   ro'yxatdan o'tkazish qatlami yo'q.

---

## Prioritetli harakat rejasi

**Shu hafta (jarayon — darhol):**
1. `git init` + birinchi commit + remote.
2. README roadmap'ini haqiqatga moslash (status inflatsiyasini yo'qotish).

**Kelasi 2 hafta (biznes — PM haydashi kerak):**
3. To'lov provayderini tanlash + hold/capture'ni yozma tasdiqlash (#1 kritik yo'l).
4. MyID shartnomasini ishga solish.

**Arxitektura — real Payme ULANMASDAN OLDIN (majburiy):**
5. **A1** — tashqi HTTP chaqiruvni DB-lock ichidan chiqarish (payments.services qayta yozish).
6. **A2** — idempotency-key + reconciliation Celery task (dual-write himoyasi).
7. **A3** — SMS/OTP'ni Celery task'ga o'tkazish.
8. **A4** — Sentry + `/healthz` + structured logging (minimal observability).

**Muhandislik backlog'i (parallel):**
9. ✅ Xarita — bajarildi (2026-07-10, react-native-maps); Yandex MapKit'ga o'tish
   dev-client bosqichiga qoldirildi.
10. ✅ Push (`expo-notifications` + token registratsiyasi + backend `notifications/push`) —
    bajarildi (2026-07-10); faqat dev-client build + EAS `projectId` qoldi.
11. Webhook imzo-tekshiruvini real provider ulanganda yozish.
12. ✅ **A5** — dizayn-spec model qarzi to'liq yopildi (2026-07-10, M7:
    InspectionPhoto, Review, Payout, CarBlockedDate, Dispute.type, auto-cancel).

---

## Bir jumlada

> **Jamoa yaxshi kod yozadi, lekin loyiha "tayyor" emas — u to'lov shartnomasi, MyID va xarita UI'siga garovga qo'yilgan. Kodni emas, shu uchta blokni hal qiling.**
