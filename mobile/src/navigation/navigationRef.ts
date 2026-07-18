import { createNavigationContainerRef } from '@react-navigation/native';

import type { RootStackParamList } from './types';

/** Komponentlardan tashqarida (masalan push bosilganda) navigatsiya uchun ref. */
export const navigationRef = createNavigationContainerRef<RootStackParamList>();

export type PushRoute =
  | { screen: 'ChatRoom'; params: { roomId: string } }
  | { screen: 'BookingDetail'; params: { bookingId: string } };

/**
 * Push `data` yukini ekran + paramlarga aylantiradi (sof funksiya — testlanadigan).
 * Backend yuboradi: `{type:"chat", room}` yoki `{type:"booking", booking}`.
 * Noma'lum/buzuq yukda `null`.
 */
export function resolvePushRoute(data: Record<string, unknown> | undefined): PushRoute | null {
  if (!data) return null;
  if (data.type === 'chat' && typeof data.room === 'string') {
    return { screen: 'ChatRoom', params: { roomId: data.room } };
  }
  if (data.type === 'booking' && typeof data.booking === 'string') {
    return { screen: 'BookingDetail', params: { bookingId: data.booking } };
  }
  return null;
}

// Sovuq startda push bosilganda navigator hali o'rnatilmagan bo'ladi
// (auth bootstrap paytida NavigationContainer ko'rsatilmaydi). Intentni shu
// yerda saqlab, container `onReady` bo'lganda bajaramiz.
let pendingPushRoute: PushRoute | null = null;

function navigateToRoute(route: PushRoute): void {
  if (route.screen === 'ChatRoom') {
    navigationRef.navigate('ChatRoom', route.params);
  } else {
    navigationRef.navigate('BookingDetail', route.params);
  }
}

/**
 * Push yukiga qarab tegishli ekranga o'tadi. Navigator hali tayyor bo'lmasa,
 * intent navbatga qo'yiladi — `flushPendingPushRoute` uni keyin bajaradi.
 */
export function navigateFromPush(data: Record<string, unknown> | undefined): void {
  const route = resolvePushRoute(data);
  if (!route) return;
  if (!navigationRef.isReady()) {
    pendingPushRoute = route;
    return;
  }
  navigateToRoute(route);
}

/**
 * Kutayotgan push-intentni bajaradi (NavigationContainer `onReady`'sidan
 * chaqiriladi — faqat foydalanuvchi autentifikatsiyadan o'tgan bo'lsa).
 */
export function flushPendingPushRoute(): void {
  if (!pendingPushRoute || !navigationRef.isReady()) return;
  const route = pendingPushRoute;
  pendingPushRoute = null;
  navigateToRoute(route);
}

/**
 * Kutayotgan intentni bekor qiladi — foydalanuvchi tizimga kirmagan holatda
 * auth-himoyalangan ekranlarga navigatsiya qilinmasligi uchun.
 */
export function clearPendingPushRoute(): void {
  pendingPushRoute = null;
}
