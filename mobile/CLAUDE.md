# RentCar Mobile — Design System & Figma Integration Rules

Guidance for implementing Figma designs (via the Figma MCP) into this codebase. Read this
before translating any design into code. The app is an **Expo / React Native** car-rental
app, **Uzbek-language**, **dark-theme only**.

**Figma source file:** `VAMRTVLbjsADFYvOQ4xclX`
(https://www.figma.com/design/VAMRTVLbjsADFYvOQ4xclX) — its `Color` / `Spacing` / `Radius`
variable collections are a 1:1 mirror of `src/lib/theme.ts`. Foundations page documents the
full token set; `02 · Mobile Screens` holds the reference screen designs.

---

## 1. Token Definitions

**Single source of truth:** [`src/lib/theme.ts`](src/lib/theme.ts). Plain TypeScript
`as const` objects — **no** Style Dictionary / theme provider / CSS variables. Every screen
imports from here; there must be **no hard-coded ("magic") colors, spacings, or radii**
anywhere else.

```ts
// src/lib/theme.ts
export const palette = {
  bg: '#0B1220', surface: '#141C2B', surfaceAlt: '#1C2739', border: '#26324A',
  primary: '#3B82F6', primaryPressed: '#2563EB',
  text: '#F1F5F9', textMuted: '#94A3B8', textFaint: '#64748B',
  success: '#22C55E', warning: '#F59E0B', danger: '#EF4444', onPrimary: '#FFFFFF',
} as const;
export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;
export const radius  = { sm: 8, md: 12, lg: 16, pill: 999 } as const;
export const typography = {
  h1: { fontSize: 28, fontWeight: '700' }, h2: { fontSize: 22, fontWeight: '700' },
  h3: { fontSize: 18, fontWeight: '600' }, body: { fontSize: 15, fontWeight: '400' },
  bodyBold: { fontSize: 15, fontWeight: '600' }, caption: { fontSize: 13, fontWeight: '400' },
  tiny: { fontSize: 11, fontWeight: '500' },
} as const;
export const theme = { palette, spacing, radius, typography } as const;
```

**Figma → code token mapping** (use these names, never raw hex, when a design uses a token):

| Figma variable | Code token | Value |
|---|---|---|
| `color/primary` | `palette.primary` | `#3B82F6` |
| `color/surface` | `palette.surface` | `#141C2B` |
| `color/text` / `textMuted` | `palette.text` / `palette.textMuted` | `#F1F5F9` / `#94A3B8` |
| `space/lg` | `spacing.lg` | `16` |
| `radius/md` | `radius.md` | `12` |

- **No transformation pipeline.** Tokens are consumed directly as JS values. If you add a
  token in Figma, add the matching key in `theme.ts` (and vice-versa) — keep them in sync by hand.
- **Semantic status colors** are mapped in [`src/lib/status.ts`](src/lib/status.ts) via a
  `Tone` union (`neutral | success | warning | danger | info`), not raw palette refs, e.g.
  `bookingStatusMeta.active = { tone: 'success' }`. Reuse these maps for any status pill.

---

## 2. Component Library

**Location:** [`src/components/`](src/components/). Small, typed, functional RN components.
No Storybook, no MDX docs — the components themselves are the contract.

| Component | Purpose | Key API |
|---|---|---|
| `Button.tsx` | Primary CTA | `variant: 'primary' \| 'secondary' \| 'danger' \| 'ghost'`, `loading`, `disabled` |
| `Badge.tsx` | Status pill | `tone: Tone`; bg/border derived as `${color}22` / `${color}55` |
| `TextField.tsx` | Labeled input | `forwardRef`, extends `TextInputProps`, `label`/`error`/`hint` |
| `CarCard.tsx` | Car list item | `car`, `onPress` |
| `Screen.tsx` | Safe-area shell | `padded`, `edges` |
| `Stepper.tsx`, `Badge.tsx` | misc | — |
| `DisputeModal`, `IncidentModal`, `StateViews` (`Loading`/`ErrorView`/`EmptyState`) | flows/states | — |

**Architecture pattern** — colocated `StyleSheet.create` at the bottom, tokens imported,
variant maps as `Record<Variant, string>`:

```tsx
// src/components/Button.tsx (shape to follow for new components)
import { palette, radius, spacing, typography } from '@/lib/theme';
type Variant = 'primary' | 'secondary' | 'danger' | 'ghost';
const bg: Record<Variant, string> = { primary: palette.primary, secondary: palette.surfaceAlt, /* … */ };

export function Button({ title, onPress, variant = 'primary', loading, disabled }: ButtonProps) {
  const isDisabled = disabled || loading;
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ disabled: isDisabled, busy: loading }}
      onPress={onPress} disabled={isDisabled}
      style={({ pressed }) => [styles.base, { backgroundColor: bg[variant] }, pressed && !isDisabled && styles.pressed]}>
      {/* … */}
    </Pressable>
  );
}
const styles = StyleSheet.create({ base: { height: 52, borderRadius: radius.md, /* … */ } });
```

Conventions: named exports (not default); `accessibilityRole` / `accessibilityState` on
interactive elements; press feedback via `pressed && styles.pressed` (opacity 0.85);
disabled = opacity 0.5.

---

## 3. Frameworks & Libraries

| Concern | Choice |
|---|---|
| Runtime | **Expo SDK ~52**, **React Native 0.76.5**, **React 18.3.1**, New Architecture on |
| Language | **TypeScript ~5.6.3**, `strict` + `noUncheckedIndexedAccess` + `noImplicitOverride` |
| Navigation | `@react-navigation/native` v7 — **native-stack** (root) + **bottom-tabs** (main) |
| Server state | **@tanstack/react-query v5** (`src/features/*/queries.ts`) |
| HTTP | **axios** (`src/api/client.ts`, single-flight 401→refresh) |
| Client state | **zustand** (`src/store/authStore.ts`) |
| Styling | **React Native `StyleSheet`** — no Tailwind/NativeWind, no styled-components |
| Build/bundler | **Expo + Metro**; Babel `babel-preset-expo` + `module-resolver` |

> ⚠️ **Do not add** a CSS-in-JS library, Tailwind, or a UI kit (NativeBase, etc.). Styling
> stays `StyleSheet.create` + `theme.ts` tokens. `@tanstack/react-query@5` requires TS ≥5.4 —
> keep `typescript ~5.6.3`.

---

## 4. Asset Management

- **Remote images** rendered with **`expo-image`** (`<Image source={uri} contentFit="cover"
  transition={150} />`), not RN `Image`. Car photos come from the **backend media**
  (`car.photos[].image`), not a CDN.
- **Placeholders:** inline URL `https://placehold.co/600x400/141C2B/64748B?text=RentCar`
  (matches `surface` / `textFaint` tokens). See `CarCard.tsx`, `CarDetailScreen.tsx`.
- **No local/bundled image assets** currently in the repo. `app.json` sets
  `assetBundlePatterns: ["**/*"]` and splash `backgroundColor: "#0B1220"`.
- **Uploads:** `expo-image-picker` → `multipart POST /cars/{id}/photos` (owner flow).
- When exporting assets from Figma, prefer remote URLs / uploaded media; only add a local
  asset (e.g. under `assets/`) for true app-shell art (icon, splash).

---

## 5. Icon System

**No icon library by design.** Icons are **emoji glyphs** rendered as `<Text>` — an explicit
decision to avoid coupling to an icon package (there is no `@expo/vector-icons` /
`react-native-svg` dependency).

```tsx
// src/navigation/MainTabs.tsx
// Ikonka kutubxonasiga bog'lanib qolmaslik uchun oddiy emoji glyph.
const icons: Record<keyof MainTabsParamList, string> = {
  Home: '🚗', Bookings: '🧾', Chat: '💬', Profile: '👤',
};
// tabBarIcon: ({ color }) => <Text style={[styles.icon, { color }]}>{icons[route.name]}</Text>
```

When a Figma design uses a vector icon, **substitute the closest emoji** (🔍 search, 📅 date,
🛡️ deposit, ⭐ rating, 💬 chat, ✓ verified). Only introduce a real icon lib if the whole app
migrates — that's a project-level decision, not a per-screen one.

---

## 6. Styling Approach

- **Method:** `StyleSheet.create` colocated at the bottom of each component/screen file;
  styles reference `theme.ts` tokens. No global stylesheet — the "global" layer is the token
  module plus the `Screen` shell.
- **Global container:** [`src/components/Screen.tsx`](src/components/Screen.tsx) wraps every
  screen with `SafeAreaView` (`react-native-safe-area-context`) + `bg` background.
- **Theme:** **dark only.** `app.json` `userInterfaceStyle: "automatic"` but the palette is a
  single dark set — do not author light-mode variants unless the project adds a light palette.
- **Responsive:** flexbox (`flex: 1`, `FlatList`) is primary; use `Dimensions.get('window')`
  for full-bleed media sizing (see `CarDetailScreen` gallery `width * 0.68`). Screens are
  portrait, single-column (`app.json` `orientation: "portrait"`).
- **Money & numbers never hard-coded from a mock:** backend returns money as **strings**
  (DRF `DecimalField`); format with `formatSom()` / `formatMoney()` from
  [`src/lib/format.ts`](src/lib/format.ts) — never `parseFloat` for display.
- **All user-facing text** goes through the Uzbek dictionary
  [`src/lib/i18n.ts`](src/lib/i18n.ts) (`t.*`) — never inline literal strings from a Figma
  label; add a key to `t` instead.

---

## 7. Project Structure

Path alias **`@/*` → `src/*`** (configured in both `tsconfig.json` `paths` and
`babel.config.js` module-resolver; Jest `moduleNameMapper` mirrors it).

```
mobile/
├── App.tsx, index.ts, app.json        # Expo entry + config
└── src/
    ├── api/          # axios client, typed endpoints, DTO types (types.ts), error shape
    ├── components/   # reusable UI (Button, Badge, TextField, CarCard, Screen, modals…)
    ├── features/     # react-query hooks per domain: cars/, bookings/, chat/, disputes/, kyc/
    ├── lib/          # theme.ts (tokens), i18n.ts, format.ts, status.ts, config.ts, hooks
    ├── navigation/   # RootNavigator (native-stack), MainTabs (bottom-tabs), types.ts
    ├── screens/      # feature screens: auth/, home/, booking/, chat/, profile/, owner/
    └── store/        # zustand (authStore)
```

**Feature-organization pattern:** UI in `screens/<feature>/`, server-state hooks in
`features/<feature>/queries.ts`, API calls in `api/<feature>.ts`, cross-cutting helpers in
`lib/`. When building a Figma screen, place it in `screens/<feature>/`, pull data via a
`features/<feature>` query hook, and compose from `components/` — do not fetch or inline
styles ad-hoc.

---

## Checklist when implementing a Figma screen

1. Colors/spacing/radii → `theme.ts` tokens (add token if genuinely new, sync with Figma).
2. Text → `t.*` keys in `i18n.ts` (Uzbek). Money → `formatSom()`. Dates → `formatDate()`.
3. Reuse `Button`, `Badge`, `TextField`, `CarCard`, `Screen`; match their prop APIs.
4. Icons → emoji glyphs. Images → `expo-image` with a `placehold.co` fallback.
5. Status pills → `status.ts` meta maps + `Badge tone`.
6. Screen file under `screens/<feature>/`, data via `features/<feature>` react-query hook.
7. Named export, `accessibilityRole` on interactive nodes, `StyleSheet.create` at bottom.
8. Verify: `npm run typecheck` (0 errors), `npm run lint`, `npm test`.
```
