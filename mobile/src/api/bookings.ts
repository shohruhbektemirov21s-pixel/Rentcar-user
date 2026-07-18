import { api } from './client';
import type {
  Booking,
  CreateBookingPayload,
  CreateIncidentPayload,
  InspectionPhoto,
  Paginated,
  UploadInspectionPhotoPayload,
} from './types';

/** Foydalanuvchi bookinglari — DRF sahifasi bo'yicha (1'dan boshlanadi). */
export async function listBookings(page = 1): Promise<Paginated<Booking>> {
  const { data } = await api.get<Paginated<Booking>>('/bookings', {
    params: { page },
  });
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

// --- Inspeksiya rasmlari (M7.2) --------------------------------------------

/** Booking'ning topshirish/qaytarish dalil-rasmlari (paginatsiz, maks 12). */
export async function listInspectionPhotos(id: string): Promise<InspectionPhoto[]> {
  const { data } = await api.get<InspectionPhoto[]>(`/bookings/${id}/inspection-photos`);
  return data;
}

/**
 * Slot rasmini yuklaydi (multipart). Bir xil (phase, slot) qayta yuklansa
 * backend eski rasmni almashtiradi.
 */
export async function uploadInspectionPhoto(
  id: string,
  payload: UploadInspectionPhotoPayload,
): Promise<InspectionPhoto> {
  const form = new FormData();
  form.append('phase', payload.phase);
  form.append('slot', String(payload.slot));
  // React Native FormData fayl obyekti: {uri, name, type}.
  form.append('image', payload.image as unknown as Blob);
  if (payload.odometer_km != null) {
    form.append('odometer_km', String(payload.odometer_km));
  }
  const { data } = await api.post<InspectionPhoto>(
    `/bookings/${id}/inspection-photos`,
    form,
    { headers: { 'Content-Type': 'multipart/form-data' } },
  );
  return data;
}
