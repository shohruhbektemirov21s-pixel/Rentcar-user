import Constants from 'expo-constants';
import * as Device from 'expo-device';
import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';

/**
 * Push bildirishnoma yordamchilari (Expo).
 *
 * Backend Expo Push xizmatidan foydalanadi — bu yerda faqat qurilma `ExpoPushToken`
 * olinadi va backend'ga yuboriladi. Haqiqiy push OLISH uchun **dev-client / release
 * build** kerak (Expo Go SDK 52'da remote push'ni qo'llab-quvvatlamaydi) — token
 * olish va ro'yxatga qo'yish mantig'i esa hozirdan to'g'ri ishlaydi.
 */

/** Ilova ochiqligida kelgan push qanday ko'rsatilishi (banner + ovoz). */
export function configureNotificationHandler(): void {
  Notifications.setNotificationHandler({
    handleNotification: async () => ({
      shouldShowAlert: true,
      shouldPlaySound: true,
      shouldSetBadge: true,
    }),
  });
}

/** Android uchun standart bildirishnoma kanali (SDK talab qiladi). */
async function ensureAndroidChannel(): Promise<void> {
  if (Platform.OS !== 'android') return;
  await Notifications.setNotificationChannelAsync('default', {
    name: 'Umumiy',
    importance: Notifications.AndroidImportance.HIGH,
    vibrationPattern: [0, 250, 250, 250],
    lightColor: '#3B82F6',
  });
}

// Joriy sessiyada backend'ga ro'yxatdan o'tkazilgan push token. Modul
// darajasida saqlanadi — signOut uni auth tokenlar o'chirilishidan OLDIN
// backend'dan o'chira olishi kerak (aks holda unregister so'rovi 401 bo'lib,
// chiqib ketgan userning push'lari qurilmaga kelaverardi).
let currentPushToken: string | null = null;

export function setCurrentPushToken(token: string | null): void {
  currentPushToken = token;
}

/** Tokenni qaytarib, holderni tozalaydi (bir marta ishlatiladi). */
export function takeCurrentPushToken(): string | null {
  const token = currentPushToken;
  currentPushToken = null;
  return token;
}

export type PushPlatform = 'ios' | 'android' | 'web';

export interface PushRegistration {
  token: string;
  platform: PushPlatform;
}

/** app.json/EAS'dan Expo project ID (SDK 53+ da token uchun majburiy). */
function getProjectId(): string | undefined {
  return (
    Constants.expoConfig?.extra?.eas?.projectId ??
    (Constants.easConfig as { projectId?: string } | undefined)?.projectId
  );
}

/**
 * Push ruxsatini so'raydi va `ExpoPushToken` oladi.
 * Emulyator/ruxsat rad etilgan/veb holatida `null` qaytaradi (jimgina).
 */
export async function registerForPushNotifications(): Promise<PushRegistration | null> {
  // Fizik qurilma bo'lmasa remote push ishlamaydi.
  if (!Device.isDevice) return null;

  await ensureAndroidChannel();

  const existing = await Notifications.getPermissionsAsync();
  let granted = existing.granted;
  if (!granted && existing.canAskAgain) {
    const requested = await Notifications.requestPermissionsAsync();
    granted = requested.granted;
  }
  if (!granted) return null;

  try {
    const projectId = getProjectId();
    const { data } = await Notifications.getExpoPushTokenAsync(
      projectId ? { projectId } : undefined,
    );
    return { token: data, platform: (Platform.OS as PushPlatform) };
  } catch {
    // projectId yo'q (dev) yoki tarmoq xatosi — push'siz davom etamiz.
    return null;
  }
}
