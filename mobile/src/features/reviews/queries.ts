import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { reviewsApi } from '@/api';
import type { CreateReviewPayload, Paginated, Review } from '@/api/types';
import { queryKeys } from '@/lib/queryClient';

/** Mashina sharhlari — birinchi sahifa (CarDetail "Sharhlar" bo'limi). */
export function useCarReviews(carId: string) {
  return useQuery<Paginated<Review>>({
    queryKey: queryKeys.carReviews(carId),
    queryFn: () => reviewsApi.listCarReviews(carId),
    enabled: !!carId,
  });
}

/** Yakunlangan booking'ga sharh qoldirish; muvaffaqiyatda tegishli keshlarni yangilaydi. */
export function useCreateReview(bookingId: string, carId?: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateReviewPayload) =>
      reviewsApi.createReview(bookingId, payload),
    onSuccess: () => {
      if (carId) {
        qc.invalidateQueries({ queryKey: queryKeys.carReviews(carId) });
        qc.invalidateQueries({ queryKey: queryKeys.car(carId) });
      }
      // rating_avg/rating_count ro'yxatlarda ham o'zgaradi.
      qc.invalidateQueries({ queryKey: ['cars'] });
    },
  });
}
