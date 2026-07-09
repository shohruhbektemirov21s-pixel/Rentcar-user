import { api } from './client';
import type {
  Booking,
  CreateBookingPayload,
  CreateIncidentPayload,
  Paginated,
} from './types';

export async function listBookings(): Promise<Paginated<Booking>> {
  const { data } = await api.get<Paginated<Booking>>('/bookings');
  return data;
}

export async function getBooking(id: string): Promise<Booking> {
  const { data } = await api.get<Booking>(`/bookings/${id}`);
  return data;
}

export async function createBooking(payload: CreateBookingPayload): Promise<Booking> {
  const { data } = await api.post<Booking>('/bookings', payload);
  return data;
}

type Transition = 'confirm' | 'start' | 'return' | 'cancel';

export async function transitionBooking(id: string, action: Transition): Promise<Booking> {
  const { data } = await api.post<Booking>(`/bookings/${id}/${action}`);
  return data;
}

export async function addIncident(
  id: string,
  payload: CreateIncidentPayload,
): Promise<Booking> {
  const { data } = await api.post<Booking>(`/bookings/${id}/incident`, payload);
  return data;
}
