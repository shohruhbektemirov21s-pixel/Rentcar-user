import { create } from 'zustand';

import { authApi, notificationsApi, registerAuthHandlers, toApiError } from '@/api';
import type { ApiError } from '@/api';
import { clearTokens, loadTokens, saveTokens } from '@/api/storage';
import type { AuthResponse, User } from '@/api/types';
import { takeCurrentPushToken } from '@/lib/push';
import { queryClient } from '@/lib/queryClient';

type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated' | 'error';

interface AuthState {
  status: AuthStatus;
  user: User | null;
  /** Bootstrap tarmoq xatosi bilan tugagan bo'lsa — retry ekrani uchun. */
  bootstrapError: ApiError | null;
  /** Ilova ochilganda saqlangan sessiyani tiklaydi. */
  bootstrap: () => Promise<void>;
  /** OTP tasdiqlangandan keyin sessiyani o'rnatadi. */
  signIn: (auth: AuthResponse) => Promise<void>;
  signOut: () => Promise<void>;
  setUser: (user: User) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  status: 'loading',
  user: null,
  bootstrapError: null,

  bootstrap: async () => {
    set({ status: 'loading', bootstrapError: null });
    const tokens = await loadTokens();
    if (!tokens) {
      set({ status: 'unauthenticated', user: null });
      return;
    }
    try {
      const user = await authApi.getMe();
      set({ status: 'authenticated', user });
    } catch (err) {
      const apiErr = toApiError(err);
      if (apiErr.status === 401 || apiErr.status === 403) {
        // Token chindan yaroqsiz (refresh ham o'tmadi) — tozalaymiz.
        await clearTokens();
        set({ status: 'unauthenticated', user: null });
        return;
      }
      // Tarmoq/server xatosi — sessiyaga TEGMAYMIZ: aks holda ilovani offline
      // ochish foydalanuvchini butunlay chiqarib yuborardi (qayta SMS OTP).
      set({ status: 'error', user: null, bootstrapError: apiErr });
    }
  },

  signIn: async (auth) => {
    await saveTokens({ access: auth.access, refresh: auth.refresh });
    set({ status: 'authenticated', user: auth.user });
  },

  signOut: async () => {
    // Tartib muhim: quyidagi ikki so'rov token HALI mavjudligida ketishi shart.
    const pushToken = takeCurrentPushToken();
    if (pushToken) {
      // Bu qurilmaga endi push kelmasin (keyingi user oldingisining
      // booking/chat bildirishnomalarini ko'rmasligi kerak).
      await notificationsApi.unregisterPushToken(pushToken).catch(() => undefined);
    }
    const tokens = await loadTokens();
    if (tokens?.refresh) {
      // Refresh token server tomonda bekor qilinadi (blacklist) — "chiqdim"
      // degandan keyin token o'g'irlangan bo'lsa ham ishlamaydi.
      await authApi.logout(tokens.refresh).catch(() => undefined);
    }
    await clearTokens();
    set({ status: 'unauthenticated', user: null });
    // Oldingi user ma'lumotlari (bookinglar, chatlar) keshda qolmasin.
    queryClient.clear();
  },

  setUser: (user) => set({ user }),
}));

// Klient 401 dan keyin refresh ham qila olmasa — bu yerdan logout bo'ladi.
registerAuthHandlers({
  onUnauthorized: () => {
    useAuthStore.setState({ status: 'unauthenticated', user: null });
    queryClient.clear();
  },
});
