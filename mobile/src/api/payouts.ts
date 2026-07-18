import { api } from './client';
import type { Paginated, Payout } from './types';

/**
 * Owner o'z payoutlarini ko'radi (admin — hammasini). Pul maydonlari string.
 * `page` — DRF sahifasi (1'dan boshlanadi).
 */
export async function listPayouts(page = 1): Promise<Paginated<Payout>> {
  const { data } = await api.get<Paginated<Payout>>('/payouts', {
    params: { page },
  });
  return data;
}
