import * as Notifications from 'expo-notifications';
import { useEffect, useRef } from 'react';

import { notificationsApi } from '@/api';
import {
  configureNotificationHandler,
  registerForPushNotifications,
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
 *   yozadi (idempotent).
 * - Chiqishdan (logout) oldin: tokenni backend'dan o'chiradi (bu qurilmaga push
 *   kelmaydi). Token `ref`da saqlanadi — logout paytida ham qo'lda bo'lishi uchun.
 * - Push bosilganda: `data` yukiga qarab chat/booking ekraniga o'tadi (sovuq
 *   start ham).
 */
export function usePushNotifications(): void {
  const status = useAuthStore((s) => s.status);
  const tokenRef = useRef<string | null>(null);

  // Sessiyaga qarab tokenni ro'yxatga qo'yish / o'chirish.
  useEffect(() => {
    let cancelled = false;

    if (status === 'authenticated') {
      void (async () => {
        const reg = await registerForPushNotifications();
        if (cancelled || !reg) return;
        tokenRef.current = reg.token;
        try {
          await notificationsApi.registerPushToken(reg.token, reg.platform);
        } catch {
          // Tarmoq/serverda xato — push'siz davom etamiz, keyingi kirishda qayta urinadi.
        }
      })();
    } else if (status === 'unauthenticated' && tokenRef.current) {
      const token = tokenRef.current;
      tokenRef.current = null;
      void notificationsApi.unregisterPushToken(token).catch(() => undefined);
    }

    return () => {
      cancelled = true;
    };
  }, [status]);

  // Bosilgan bildirishnoma → deep-link (ilova ochiq yoki fondan qaytganda).
  useEffect(() => {
    const sub = Notifications.addNotificationResponseReceivedListener((response) => {
      navigateFromPush(
        response.notification.request.content.data as Record<string, unknown> | undefined,
      );
    });

    // Sovuq start: ilova push bosish orqali ochilgan bo'lsa.
    void Notifications.getLastNotificationResponseAsync().then((response) => {
      if (response) {
        navigateFromPush(
          response.notification.request.content.data as Record<string, unknown> | undefined,
        );
      }
    });

    return () => sub.remove();
  }, []);
}
