import { api } from './client';
import type { Paginated, Payout } from './types';

/** Owner o'z payoutlarini ko'radi (admin — hammasini). Pul maydonlari string. */
export async function listPayouts(): Promise<Paginated<Payout>> {
  const { data } = await api.get<Paginated<Payout>>('/payouts');
  return data;
}
