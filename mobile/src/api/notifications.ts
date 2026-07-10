import { api } from './client';
import type { PushPlatform } from '@/lib/push';

/** Qurilma push tokenini backend'ga bog'laydi (idempotent). */
export async function registerPushToken(token: string, platform: PushPlatform): Promise<void> {
  await api.post('/notifications/push-tokens', { token, platform });
}

/** Tokenni o'chiradi (logout paytida — bu qurilmaga endi push kelmaydi). */
export async function unregisterPushToken(token: string): Promise<void> {
  await api.delete('/notifications/push-tokens', { data: { token } });
}
