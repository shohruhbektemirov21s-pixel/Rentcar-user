import { api } from './client';
import type { CreateReviewPayload, Paginated, Review } from './types';

/** Yakunlangan booking bo'yicha sharh qoldirish (ishtirokchi). */
export async function createReview(
  bookingId: string,
  payload: CreateReviewPayload,
): Promise<Review> {
  const { data } = await api.post<Review>(`/bookings/${bookingId}/reviews`, payload);
  return data;
}

/** Mashina bookinglari bo'yicha yozilgan sharhlar (DRF sahifasi, 1'dan). */
export async function listCarReviews(
  carId: string,
  page = 1,
): Promise<Paginated<Review>> {
  const { data } = await api.get<Paginated<Review>>(`/cars/${carId}/reviews`, {
    params: { page },
  });
  return data;
}
