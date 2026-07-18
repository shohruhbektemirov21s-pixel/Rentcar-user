import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query';

import { chatApi } from '@/api';
import type { MessagesPageParam } from '@/api/chat';
import { nextPageParam } from '@/lib/pagination';
import { queryKeys } from '@/lib/queryClient';

/**
 * DRF `previous` havolasidan ESKIROQ sahifa raqamini ajratadi. URL bor-u,
 * `page` parametri bo'lmasa — bu 1-sahifa (DRF birinchi sahifa havolasidan
 * `page=1` ni olib tashlaydi). `null` → `undefined` (eskiroq sahifa yo'q).
 * Sof funksiya — birlik testlari uchun eksport qilinadi.
 */
export function olderPageParam(previous: string | null): number | undefined {
  if (!previous) return undefined;
  return nextPageParam(previous) ?? 1;
}

export function useChatRooms() {
  return useInfiniteQuery({
    queryKey: queryKeys.chatRooms,
    queryFn: ({ pageParam }) => chatApi.listRooms(pageParam),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => nextPageParam(lastPage.next),
  });
}

/**
 * Xona xabarlari: backend eng eski→yangi tartibda beradi, shuning uchun
 * dastlab OXIRGI sahifani (`page=last`, eng yangi xabarlar) olamiz.
 * "Keyingi sahifa" bu yerda bitta ESKIROQ sahifa — DRF `previous` havolasi.
 */
export function useChatMessages(roomId: string) {
  return useInfiniteQuery({
    queryKey: queryKeys.chatMessages(roomId),
    queryFn: ({ pageParam }) => chatApi.listMessages(roomId, pageParam),
    initialPageParam: 'last' as MessagesPageParam,
    getNextPageParam: (lastPage) => olderPageParam(lastPage.previous),
    enabled: !!roomId,
  });
}

/** Booking uchun xona get-or-create (BookingDetail'dan chatga kirish). */
export function useOpenRoom() {
  return useMutation({
    mutationFn: (bookingId: string) => chatApi.openRoom(bookingId),
  });
}

export function useSendMessage(roomId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (text: string) => chatApi.sendMessage(roomId, text),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.chatMessages(roomId) });
      qc.invalidateQueries({ queryKey: queryKeys.chatRooms });
    },
  });
}

export function useMarkRoomRead(roomId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => chatApi.markRead(roomId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.chatRooms });
    },
  });
}
