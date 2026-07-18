import axios, {
  type AxiosError,
  type AxiosInstance,
  type InternalAxiosRequestConfig,
} from 'axios';

import { API_URL, REQUEST_TIMEOUT_MS } from '@/lib/config';

import { toApiError } from './errors';
import { clearTokens, loadTokens, saveAccessToken, saveTokens } from './storage';

/**
 * Markaziy HTTP klient:
 *  - har so'rovga access tokenni qo'yadi;
 *  - 401 kelsa refresh tokendan yangi access oladi va so'rovni QAYTA yuboradi
 *    (single-flight — bir vaqtda faqat bitta refresh, qolganlar kutadi);
 *  - refresh ham muvaffaqiyatsiz bo'lsa → tokenlarni tozalaydi va logout signali.
 */

let onUnauthorized: (() => void) | null = null;

/** Auth store ishga tushganda logout ishlovchisini ro'yxatdan o'tkazadi. */
export function registerAuthHandlers(handlers: { onUnauthorized: () => void }): void {
  onUnauthorized = handlers.onUnauthorized;
}

export const api: AxiosInstance = axios.create({
  baseURL: API_URL,
  timeout: REQUEST_TIMEOUT_MS,
  headers: { 'Content-Type': 'application/json' },
});

// --- Request: access tokenni biriktirish ----------------------------------
api.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  // refresh so'roviga eski access tokenni qo'ymaymiz.
  if (config.headers.get('X-Skip-Auth')) {
    config.headers.delete('X-Skip-Auth');
    return config;
  }
  const tokens = await loadTokens();
  if (tokens?.access) {
    config.headers.set('Authorization', `Bearer ${tokens.access}`);
  }
  return config;
});

// --- Response: 401 → refresh → retry --------------------------------------
type RetriableConfig = InternalAxiosRequestConfig & { _retried?: boolean };

let refreshPromise: Promise<string | null> | null = null;

/**
 * Yangi access token oladi. Single-flight: parallel chaqiruvlar (HTTP 401
 * interceptor, WS 4401 va h.k.) BITTA so'rovni bo'lishadi — backend rotatsiya
 * (ROTATE_REFRESH_TOKENS + blacklist) rejimida ikkinchi parallel refresh eski
 * token bilan 401 olib, sessiyani bekorga tugatib yuborardi.
 */
export function refreshAccessToken(): Promise<string | null> {
  refreshPromise ??= doRefresh().finally(() => {
    refreshPromise = null;
  });
  return refreshPromise;
}

async function doRefresh(): Promise<string | null> {
  const tokens = await loadTokens();
  if (!tokens?.refresh) return null;
  try {
    // Interceptorlardan chetlab, xom axios bilan — cheksiz sikl bo'lmasin.
    const { data } = await axios.post<{ access: string; refresh?: string }>(
      `${API_URL}/auth/token/refresh`,
      { refresh: tokens.refresh },
      { timeout: REQUEST_TIMEOUT_MS },
    );
    if (data.refresh) {
      // Rotatsiya: eski refresh blacklist'da — yangisini saqlamasak keyingi
      // refresh 401 bo'lib, foydalanuvchi har ~1 soatda majburan chiqib ketadi.
      await saveTokens({ access: data.access, refresh: data.refresh });
    } else {
      await saveAccessToken(data.access);
    }
    return data.access;
  } catch {
    return null;
  }
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetriableConfig | undefined;
    const status = error.response?.status;

    if (status === 401 && original && !original._retried) {
      original._retried = true;

      // Single-flight refreshAccessToken ichida — WS bilan ham bo'lishiladi.
      const newAccess = await refreshAccessToken();

      if (newAccess) {
        original.headers.set('Authorization', `Bearer ${newAccess}`);
        return api(original);
      }

      // Refresh ham ishlamadi — sessiyani tugatamiz.
      await clearTokens();
      onUnauthorized?.();
    }

    return Promise.reject(toApiError(error));
  },
);
