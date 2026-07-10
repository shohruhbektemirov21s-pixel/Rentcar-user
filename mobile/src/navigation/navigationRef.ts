import { createNavigationContainerRef } from '@react-navigation/native';

import type { RootStackParamList } from './types';

/** Komponentlardan tashqarida (masalan push bosilганда) navigatsiya uchun ref. */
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

/** Push yukiga qarab tegishli ekranga o'tadi (navigator tayyor bo'lsa). */
export function navigateFromPush(data: Record<string, unknown> | undefined): void {
  const route = resolvePushRoute(data);
  if (!route || !navigationRef.isReady()) return;
  if (route.screen === 'ChatRoom') {
    navigationRef.navigate('ChatRoom', route.params);
  } else {
    navigationRef.navigate('BookingDetail', route.params);
  }
}
