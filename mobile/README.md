# RentCar — Mobil ilova (Expo + React Native)

Mashina ijara ilovasining mobil klienti. Backend REST API (`../backend`) bilan
ishlaydi. TypeScript, `expo`, `react-navigation`, `@tanstack/react-query`,
`zustand` va `expo-secure-store` asosida qurilgan.

## Texnologiyalar

| Qatlam | Tanlov | Sabab |
|--------|--------|-------|
| Framework | Expo SDK 52 (RN 0.76) | Bitta kod → iOS + Android, OTA yangilanish |
| Til | TypeScript (strict) | Backend DTO'lariga tip-xavfsiz moslik |
| Navigatsiya | react-navigation (native-stack + bottom-tabs) | README'da tanlangan |
| Server holati | @tanstack/react-query | Kesh, refetch, retry siyosati markazda |
| Klient holati | zustand | Yengil auth store |
| Tarmoq | axios + interceptorlar | JWT biriktirish + 401 da avtomatik refresh |
| Xavfsiz saqlash | expo-secure-store | Tokenlar Keychain/Keystore'da |
| Joylashuv | expo-location | "Yaqinimdagi mashinalar" geo-qidiruvi |

## Papka strukturasi

```
src/
├── api/          # axios klient, endpoint modullari, DTO tiplar, xato normalizatsiyasi
│   ├── client.ts     # interceptorlar + single-flight token refresh
│   ├── auth.ts / kyc.ts / cars.ts / bookings.ts
│   ├── storage.ts    # SecureStore token saqlash
│   ├── errors.ts     # ApiError + backend {error:{...}} → Error
│   └── types.ts      # backend serializerlariga 1:1 mos DTO
├── store/        # zustand auth store (bootstrap / signIn / signOut)
├── features/     # react-query hook'lari (cars, bookings, kyc)
├── navigation/   # RootNavigator (auth/app switch) + MainTabs
├── screens/      # auth · home · booking · chat · profile
├── components/   # Button, TextField, CarCard, Badge, Stepper, Incident/DisputeModal…
└── lib/          # theme, i18n (uz), format, dates, useLocation, config
```

## Backend API bilan moslik

Ilova backend kontraktiga **aniq** mos keladi:

- Endpointlar **trailing slash'siz** (`/api/cars`, `/api/auth/verify-otp`).
- Pul maydonlari DRF `DecimalField` — **string** sifatida keladi, hech qachon
  `parseFloat` bilan saqlanmaydi, faqat ko'rsatishda formatlanadi (`lib/format.ts`).
- Xatolar yagona `{"error": {"code", "message", "details"}}` formatida —
  `ApiError` orqali normallashtiriladi.
- JWT: access (30 daq) + refresh (30 kun). 401 kelsa klient avtomatik
  `/auth/token/refresh` qiladi va so'rovni qayta yuboradi; muvaffaqiyatsiz
  bo'lsa — sessiya tugaydi.
- `DEBUG=True` da backend OTP'ni `debug_code` sifatida qaytaradi — ilova uni
  avtomatto'ldiradi (dev qulaylik).

## Ishga tushirish

```bash
# 0. Backend ishlab turgan bo'lsin (../backend → runserver, DEBUG=True dev uchun)

# 1. Bog'liqliklar
cd mobile
npm install

# 2. API manzilini sozlash (.env)
cp .env.example .env
#   - iOS simulator:     http://localhost:8000/api
#   - Android emulator:  http://10.0.2.2:8000/api
#   - Real qurilma:      http://<KOMPYUTER-LAN-IP>:8000/api

# 3. Ishga tushirish
npx expo start
#   i — iOS simulator, a — Android emulator, yoki Expo Go bilan QR skaner
```

## Sifat tekshiruvi

```bash
npm run typecheck   # tsc --noEmit
npm run lint        # eslint
```

## Amalga oshirilgan oqimlar (M1–M6)

- **Auth:** telefon → SMS OTP → JWT (qayta yuborish taymeri, DEBUG avtomatto'ldirish).
- **KYC:** MyID orqali pasport/prava tekshiruvi holati; ijara faqat
  `can_rent=true` da.
- **Mashinalar:** geo-qidiruv (joylashuv asosida), qidiruv, karusel, egasiga
  qo'ng'iroq.
- **Ijara + Zalog:** sana/kun tanlash, narx hisobi, holat mashinasi
  (confirm → start → return / cancel), zalog holati (held/captured/released),
  zarar/jarima (incident) kiritish.
- **M4 — Chat:** real-time WebSocket chat (`features/chat/useChatSocket.ts` —
  token SecureStore'dan, avtomatik qayta-ulanish), "Xabarlar" tab
  (`ChatRoomsScreen`) + suhbat ekrani (`ChatScreen`), Booking detalidan
  "Egasi bilan yozishish". REST zaxira (WS uzilganda) + o'qildi belgilash.
- **M5 — Dispute:** Booking detalida zalog `captured` bo'lsa ijarachi uchun
  "E'tiroz bildirish" (`DisputeModal`) + nizo holati/admin javobini ko'rsatish
  (`features/disputes/`).
- **M6 — Polish:** bo'sh/xato holatlar, ulanish banneri, to'liq i18n (uz),
  hard-code matn/rang yo'q.

## WebSocket (M4)

WS bazaviy manzil `lib/config.ts` dagi `API_URL` dan hosil qilinadi:
`http→ws`, `https→wss`, oxiridagi `/api` olib tashlanadi. Xona URL'i:
`ws(s)://<host>/ws/chat/{roomId}/?token=<ACCESS_JWT>` (RN header qo'ya olmaydi —
token query paramda).

## Hali qolgan (roadmap)

- **Xarita:** Yandex MapKit (`react-native-yamap`) — native dev-build va API
  kalit talab qiladi (Expo Go'da ishlamaydi).
- **Push:** Expo Push / FCM (`notifications`).
- **Chat rasm yuborish:** backend qo'llab-quvvatlaydi (`image` maydoni); mobil UI
  hozircha faqat matn yuboradi.
```
