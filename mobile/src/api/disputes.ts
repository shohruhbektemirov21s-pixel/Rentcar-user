import { api } from './client';
import type { Dispute, Paginated } from './types';

/** Ijarachi zalog ushlanishiga e'tiroz bildiradi. */
export async function openDispute(bookingId: string, reason: string): Promise<Dispute> {
  const { data } = await api.post<Dispute>(`/bookings/${bookingId}/dispute`, { reason });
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
