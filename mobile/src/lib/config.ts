import Constants from 'expo-constants';

/**
 * API bazaviy manzili. Ustuvorlik:
 *   1. EXPO_PUBLIC_API_URL muhit o'zgaruvchisi (.env)
 *   2. app.json → expo.extra.apiUrl
 *   3. localhost (fallback)
 */
const fromEnv = process.env.EXPO_PUBLIC_API_URL;
const fromExtra = (Constants.expoConfig?.extra as { apiUrl?: string } | undefined)?.apiUrl;

export const API_URL = (fromEnv || fromExtra || 'http://localhost:8000/api').replace(/\/$/, '');

/**
 * API manzilini WebSocket bazaviy manziliga aylantiradi:
 *   http→ws, https→wss, oxiridagi `/api` olib tashlanadi.
 * Masalan: `https://host/api` → `wss://host`. Sof funksiya — testlanadigan.
 */
export function toWsBase(apiUrl: string): string {
  return apiUrl.replace(/^http/, 'ws').replace(/\/api$/, '');
}

/** WebSocket bazaviy manzili (API_URL'dan hosil qilinadi). */
export const WS_URL = toWsBase(API_URL);

/** Chat xonasi WebSocket manzili (token query paramda — RN header qo'ya olmaydi). */
export function chatSocketUrl(roomId: string, token: string): string {
  return `${WS_URL}/ws/chat/${roomId}/?token=${encodeURIComponent(token)}`;
}

// Tarmoq so'rovi vaqti (ms).
export const REQUEST_TIMEOUT_MS = 15_000;

// SMS OTP uzunligi (backend bilan bir xil — 6 xonali).
export const OTP_LENGTH = 6;

// Qidiruv radiusi (km) standart qiymati.
export const DEFAULT_SEARCH_RADIUS_KM = 5;

// __DEV__ rejimida backend `debug_code` qaytaradi — uni avtomatto'ldiramiz.
export const IS_DEV = __DEV__;
