import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { chatApi } from '@/api';
import type { ChatMessage, ChatRoom, Paginated } from '@/api/types';
import { queryKeys } from '@/lib/queryClient';

export function useChatRooms() {
  return useQuery<Paginated<ChatRoom>>({
    queryKey: queryKeys.chatRooms,
    queryFn: () => chatApi.listRooms(),
  });
}

export function useChatMessages(roomId: string) {
  return useQuery<Paginated<ChatMessage>>({
    queryKey: queryKeys.chatMessages(roomId),
    queryFn: () => chatApi.listMessages(roomId),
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
