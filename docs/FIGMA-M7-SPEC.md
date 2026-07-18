# Figma M7 ekranlari — yozishga tayyor spec (2026-07-19)

**Fayl:** https://www.figma.com/design/VAMRTVLbjsADFYvOQ4xclX
**Holat:** MCP akkaunti (`shohruhbektemirov21s@gmail.com`, View-seat, Starter) faylga
kira olmadi — fayl "Jahongir Webs" jamoasi draftlarida. **Blokdan chiqish:** fayl
egasi shu emailga editor huquqi berishi kerak. Huquq ochilgach quyidagi spec bitta
`use_figma` seansida chiziladi.

Barcha spec joriy koddan tekshirilgan (`lib/i18n.ts`, `lib/status.ts`, tegishli
ekranlar). Token nomlari fayldagi mavjud variable'lar: `color/*`, `space/*`,
`radius/*` (theme.ts bilan 1:1). Barcha freymlar 390×844, mavjud 450px qadam bilan
x2700 dan boshlab joylashadi.

## Mavjud freymlar (02 · Mobile Screens)

Home (x0) · Car Detail (x450, sharh yo‘q — pre-M7) · Auth·Telefon (x900) ·
Auth·OTP (x1350) · Create Booking (x1800) · Booking Detail (x2250, pre-M7).

## Qo‘shiladigan/yangilanadigan freymlar

### a. «Chat · Suhbat» (x2700) — YO‘Q
Ixtiyoriy ogohlantirish banneri (tiny/`color/warning`, `color/surface` fonda):
"Ulanmoqda…" / "Ulanish yo'q — qayta urinilmoqda". Xabarlar ro‘yxati: padding
`space/lg`, gap `space/xs`; ularniki chapda (`color/surface`, 1px `color/border`,
`radius/lg`, yuqori-chap `radius/sm`, matn `color/text`), meniki o‘ngda
(`color/primary`, yuqori-o‘ng `radius/sm`, matn `color/onPrimary`), maxWidth 80%.
Input bar: `color/surface` + yuqori `color/border`; pill input (min-h 44,
`color/bg`, placeholder "Xabar yozing…" `color/textFaint`) + primary h44
"Yuborish". Bo‘sh holat: "Xabar yo'q. Birinchi bo'lib yozing".

### b. «Booking Detail · M7 Faol» (x3150) — yangilash/variant
Sarlavha h2 + Badge "Faol" (success: `color/success` 13% fon / 33% border) +
raqam caption. Karta-1: "Boshlanish sanasi / Tugash sanasi / kun / Jami" (Jami h3
`color/primary`). Karta-2 "Zalog": summa h3 + Badge "Bloklangan" (warning).
YANGI inspeksiya kartasi: sarlavha "Topshirish rasmlari" (pre) / "Qaytarish
rasmlari" (post), hint "Mashina holatini 6 rakursda suratga oling — nizolarda
dalil bo'ladi", 2×3 katak (31% en, `radius/md`, bo‘sh = 1px dashed
`color/border`, `color/surfaceAlt`, "＋" `color/primary`), tiny yorliqlar: Old,
Orqa, Chap, O'ng, Salon, Odometr ("· 45000 km"). Futer (surface, top border, gap
`space/sm`) owner@active: secondary "Egasi bilan yozishish", primary
"Qaytarish", secondary "Zarar / jarima kiritish". Renter@completed: + primary
"Baho berish", danger "E'tiroz bildirish". Mavjud-nizo kartasi: "Sizning
e'tirozingiz" + Badge "Ko'rib chiqilmoqda" (warning) + sabab + "Admin javobi".

### c. «Payouts · To'lovlarim» (x3600) — YO‘Q
Nav "To'lovlarim". Kartalar (`color/surface`, `radius/lg`, 1px `color/border`,
padding `space/md`): mashina nomi h3 + Badge "Kutilmoqda" (warning) yoki
"To'langan" (success); sana-oralig‘i caption; divider; qatorlar "Jami ijara",
"Komissiya" ("− " prefiks, 15%), "Sof summa" h3 `color/success`; to‘langan
kartada tiny `color/textFaint` "To'langan: 12.07.2026". Bitta pending + bitta
paid karta ko‘rsatilsin. Bo‘sh holat: "Hozircha to'lovlar yo'q" / "Ijara
yakunlangach, sizga tegishli summa shu yerda ko'rinadi".

### d. «Dispute · E'tiroz modal» (x4050) — YO‘Q
Bottom-sheet (`color/surface`, yuqori radiuslar `radius/lg`, padding `space/lg`,
past `space/xxl`), backdrop #000 66%. h2 "E'tiroz bildirish", hint caption
"Zalog ushlanishiga rozi bo'lmasangiz, admin ko'rib chiqadi". "E'tiroz turi" + 4
chip: **Zalog (tanlangan), Zarar, Xizmat, Boshqa** — chip h40 `radius/md`, oddiy
`color/surfaceAlt`+`color/border`, tanlangan `color/primary` 13% fon + primary
border/matn. TextField "E'tiroz sababi" (multiline, ph "Nima uchun rozi
emassiz?"). Ikki teng tugma: secondary "Bekor qilish" + primary "Yuborish".
(Rasm-dalil inspeksiya gridida — modalda yo‘q, kod shunday.)

### e. «Owner · Mashina qo'shish» (x4500) — YO‘Q
Nav "Mashina qo'shish" (edit: "Mashinani tahrirlash"). 2-ustunli qatorlar:
Marka/Model ("Chevrolet"/"Malibu"), Yil/Davlat raqami ("2020"/"01 A 123 BC").
So‘ng: "Kunlik narx (so'm)" ph 150000; "Zalog (ixtiyoriy) (so'm)" hint "Bo'sh
qoldirsangiz narxning 30% i avtomatik olinadi"; "Kunlik km limiti (km)" ph 200,
hint "Bo'sh qoldirsangiz — cheksiz". Segment "Yoqilg'i siyosati": **"To'liq →
to'liq" (tanlangan) | "Bir xil darajada"**. "Texpasport raqami (ixtiyoriy)" ph
AAF1234567; "Manzil"; "Tavsif" textarea. "Joylashuv" bo‘limi: yashil qator
"Joylashuv belgilandi: 41.31100, 69.27980" + secondary "Joriy joylashuvni
ishlatish". Edit-rejim: status chiplari "Bo'sh | Ta'mirda | Yashirilgan";
"Rasmlar" 96×96 thumb'lar (qizil ✕ badge) + dashed "＋"; ghost "Mashinani
o'chirish". Yopishqoq futer primary: "Mashinani qo'shish" (edit: "Saqlash").

### f. «Car Detail · Sharhlar» (x4950) — variant
Mavjud freymga qo‘shimchalar: sarlavha ostida bodyBold `color/warning`
"★ 4.8 (12)"; spec kartaga "Kunlik km limiti → 200 km" (yoki "Cheksiz") va
"Yoqilg'i siyosati → To'liq → to'liq" qatorlari. Yangi h3 "Sharhlar" bo‘limi:
sharh kartalari (`radius/md`, surface, border) — "★★★★★" (warning) + sana
caption (`color/textFaint`), muallif caption (`color/textMuted`), matn; so‘ng
secondary "Yana ko'rsatish". Bo‘sh variant: "Hozircha sharhlar yo'q". Futer:
primary "Ijaraga olish"; KYC-tasdiqlanmagan variant: warning caption "Ijara
olish uchun avval shaxsingizni tasdiqlang (KYC)" + "Tasdiqlashga o'tish".
