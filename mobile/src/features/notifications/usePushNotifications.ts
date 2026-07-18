import * as Notifications from 'expo-notifications';
import { useEffect } from 'react';

import { notificationsApi } from '@/api';
import {
  configureNotificationHandler,
  registerForPushNotifications,
  setCurrentPushToken,
  takeCurrentPushToken,
} from '@/lib/push';
import { navigateFromPush } from '@/navigation/navigationRef';
import { useAuthStore } from '@/store/authStore';

// Ilova ochiqligida push qanday ko'rsatilishi — modul yuklanishida bir marta.
configureNotificationHandler();

/**
 * Push tokenni sessiya bilan sinxron ushlaydi va bosilgan bildirishnomani
 * tegishli ekranga bog'laydi.
 *
 * - Autentifikatsiyadan so'ng: ruxsat so'raydi, `ExpoPushToken` oladi, backend'ga
 *   yozadi (idempotent). Token `lib/push` holderida saqlanadi — asosiy
 *   unregister endi `authStore.signOut` ichida, auth token hali mavjudligida.
 * - Push bosilganda: `data` yukiga qarab chat/booking ekraniga o'tadi (sovuq
 *   start ham).
 */
export function usePushNotifications(): void {
  const status = useAuthStore((s) => s.status);

  // Sessiyaga qarab tokenni ro'yxatga qo'yish / o'chirish.
  useEffect(() => {
    let cancelled = false;

    if (status === 'authenticated') {
      void (async () => {
        const reg = await registerForPushNotifications();
        if (cancelled || !reg) return;
        setCurrentPushToken(reg.token);
        try {
          await notificationsApi.registerPushToken(reg.token, reg.platform);
        } catch {
          // Tarmoq/serverda xato — push'siz davom etamiz, keyingi kirishda qayta urinadi.
        }
      })();
    } else if (status === 'unauthenticated') {
      // signOut odatda tokenni o'zi o'chirib bo'lgan (holder bo'sh qaytadi);
      // bu tarmoq faqat 401-forced logout uchun zaxira urinish.
      const token = takeCurrentPushToken();
      if (token) {
        void notificationsApi.unregisterPushToken(token).catch(() => undefined);
      }
    }

    return () => {
      cancelled = true;
    };
  }, [status]);

  // Bosilgan bildirishnoma → deep-link (ilova ochiq yoki fondan qaytganda).
  useEffect(() => {
    const handleResponse = (response: Notifications.NotificationResponse) => {
      // Aniq chiqib ketgan foydalanuvchini auth-himoyalangan ekranga olib
      // bormaymiz. Bootstrap paytida (loading/error) esa navigateFromPush
      // intentni navbatga saqlaydi va u onReady'da hal bo'ladi.
      if (useAuthStore.getState().status === 'unauthenticated') return;
      navigateFromPush(
        response.notification.request.content.data as Record<string, unknown> | undefined,
      );
    };

    const sub = Notifications.addNotificationResponseReceivedListener(handleResponse);

    // Sovuq start: ilova push bosish orqali ochilgan bo'lsa. Navigator hali
    // tayyor bo'lmasa, navigateFromPush intentni navbatga saqlaydi.
    void Notifications.getLastNotificationResponseAsync().then((response) => {
      if (response) handleResponse(response);
    });

    return () => sub.remove();
  }, []);
}
