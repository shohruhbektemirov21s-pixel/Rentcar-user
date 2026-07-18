import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';

import { bookingsApi } from '@/api';
import type {
  Booking,
  CreateBookingPayload,
  CreateIncidentPayload,
  InspectionPhoto,
  UploadInspectionPhotoPayload,
} from '@/api/types';
import { nextPageParam } from '@/lib/pagination';
import { queryKeys } from '@/lib/queryClient';

/** Foydalanuvchi bookinglari — cheksiz paginatsiya (DRF page=N, PAGE_SIZE=20). */
export function useBookings() {
  return useInfiniteQuery({
    queryKey: queryKeys.bookings,
    queryFn: ({ pageParam }) => bookingsApi.listBookings(pageParam),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => nextPageParam(lastPage.next),
  });
}

export function useBooking(id: string) {
  return useQuery<Booking>({
    queryKey: queryKeys.booking(id),
    queryFn: () => bookingsApi.getBooking(id),
    enabled: !!id,
  });
}

export function useCreateBooking() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateBookingPayload) => bookingsApi.createBooking(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.bookings });
    },
  });
}

type Transition = 'confirm' | 'start' | 'return' | 'cancel';

export function useBookingTransition(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (action: Transition) => bookingsApi.transitionBooking(id, action),
    onSuccess: (booking) => {
      qc.setQueryData(queryKeys.booking(id), booking);
      qc.invalidateQueries({ queryKey: queryKeys.bookings });
    },
  });
}

export function useAddIncident(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateIncidentPayload) => bookingsApi.addIncident(id, payload),
    onSuccess: (booking) => {
      qc.setQueryData(queryKeys.booking(id), booking);
      qc.invalidateQueries({ queryKey: queryKeys.bookings });
    },
  });
}

// --- Inspeksiya rasmlari (M7.2) --------------------------------------------

export function useInspectionPhotos(bookingId: string, enabled = true) {
  return useQuery<InspectionPhoto[]>({
    queryKey: queryKeys.inspectionPhotos(bookingId),
    queryFn: () => bookingsApi.listInspectionPhotos(bookingId),
    enabled: enabled && !!bookingId,
  });
}

export function useUploadInspectionPhoto(bookingId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: UploadInspectionPhotoPayload) =>
      bookingsApi.uploadInspectionPhoto(bookingId, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.inspectionPhotos(bookingId) });
    },
  });
}
