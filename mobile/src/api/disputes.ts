import { api } from './client';
import type { Dispute, DisputeType, Paginated } from './types';

/** Ijarachi zalog ushlanishiga e'tiroz bildiradi (M7: turi bilan). */
export async function openDispute(
  bookingId: string,
  reason: string,
  type: DisputeType = 'deposit',
): Promise<Dispute> {
  const { data } = await api.post<Dispute>(`/bookings/${bookingId}/dispute`, {
    reason,
    type,
  });
  return data;
}

export async function listDisputes(): Promise<Paginated<Dispute>> {
  const { data } = await api.get<Paginated<Dispute>>('/disputes');
  return data;
}

export async function getDispute(id: string): Promise<Dispute> {
  const { data } = await api.get<Dispute>(`/disputes/${id}`);
  return data;
}
