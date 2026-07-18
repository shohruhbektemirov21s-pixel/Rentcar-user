import {
  useInfiniteQuery,
  useMutation,
  useQueryClient,
} from '@tanstack/react-query';

import { reviewsApi } from '@/api';
import type { CreateReviewPayload } from '@/api/types';
import { nextPageParam } from '@/lib/pagination';
import { queryKeys } from '@/lib/queryClient';

/**
 * Mashina sharhlari (CarDetail "Sharhlar" bo'limi) — cheksiz paginatsiya;
 * keyingi sahifa "Yana ko'rsatish" tugmasi bilan yuklanadi.
 */
export function useCarReviews(carId: string) {
  return useInfiniteQuery({
    queryKey: queryKeys.carReviews(carId),
    queryFn: ({ pageParam }) => reviewsApi.listCarReviews(carId, pageParam),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => nextPageParam(lastPage.next),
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
