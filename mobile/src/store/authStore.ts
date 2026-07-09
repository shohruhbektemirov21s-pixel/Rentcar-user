import { create } from 'zustand';

import { authApi, registerAuthHandlers } from '@/api';
import { clearTokens, loadTokens, saveTokens } from '@/api/storage';
import type { AuthResponse, User } from '@/api/types';

type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated';

interface AuthState {
  status: AuthStatus;
  user: User | null;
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

  bootstrap: async () => {
    const tokens = await loadTokens();
    if (!tokens) {
      set({ status: 'unauthenticated', user: null });
      return;
    }
    try {
      const user = await authApi.getMe();
      set({ status: 'authenticated', user });
    } catch {
      // Token yaroqsiz — tozalaymiz.
      await clearTokens();
      set({ status: 'unauthenticated', user: null });
    }
  },

  signIn: async (auth) => {
    await saveTokens({ access: auth.access, refresh: auth.refresh });
    set({ status: 'authenticated', user: auth.user });
  },

  signOut: async () => {
    await clearTokens();
    set({ status: 'unauthenticated', user: null });
  },

  setUser: (user) => set({ user }),
}));

// Klient 401 dan keyin refresh ham qila olmasa — bu yerdan logout bo'ladi.
registerAuthHandlers({
  onUnauthorized: () => {
    useAuthStore.setState({ status: 'unauthenticated', user: null });
  },
});
