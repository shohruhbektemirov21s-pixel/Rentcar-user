import { QueryClient } from '@tanstack/react-query';

import { ApiError } from '@/api';

/**
 * Global react-query sozlamalari. Auth xatolarida (401/403) qayta urinmaymiz —
 * bu klientdagi refresh/logout mantiqi bilan takrorlanmasin.
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      retry: (failureCount, error) => {
        if (error instanceof ApiError && error.status && error.status < 500) return false;
        return failureCount < 2;
      },
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: false,
    },
  },
});

/** Butun ilovada bir xil query kalitlari — noto'g'ri yozuvdan saqlaydi. */
export const queryKeys = {
  me: ['me'] as const,
  kyc: ['kyc'] as const,
  cars: (params: unknown) => ['cars', params] as const,
  myCars: ['myCars'] as const,
  car: (id: string) => ['car', id] as const,
  bookings: ['bookings'] as const,
  booking: (id: string) => ['booking', id] as const,
  chatRooms: ['chatRooms'] as const,
  chatMessages: (roomId: string) => ['chatMessages', roomId] as const,
  disputes: ['disputes'] as const,
  dispute: (id: string) => ['dispute', id] as const,
  carReviews: (carId: string) => ['carReviews', carId] as const,
  inspectionPhotos: (bookingId: string) => ['inspectionPhotos', bookingId] as const,
  payouts: ['payouts'] as const,
};
