import { api } from './client';
import type { ChatMessage, ChatRoom, Paginated } from './types';

/**
 * Xabarlar sahifasi parametri: raqam yoki DRF'ning `last` qiymati
 * (backend xabarlarni eng eski→yangi tartibda beradi, shuning uchun eng
 * so'nggi xabarlar OXIRGI sahifada turadi).
 */
export type MessagesPageParam = number | 'last';

export async function listRooms(page = 1): Promise<Paginated<ChatRoom>> {
  const { data } = await api.get<Paginated<ChatRoom>>('/chat/rooms', { params: { page } });
  return data;
}

/** Booking uchun chat xonasini get-or-create. */
export async function openRoom(bookingId: string): Promise<ChatRoom> {
  const { data } = await api.post<ChatRoom>('/chat/rooms', { booking: bookingId });
  return data;
}

export async function listMessages(
  roomId: string,
  page: MessagesPageParam = 'last',
): Promise<Paginated<ChatMessage>> {
  const { data } = await api.get<Paginated<ChatMessage>>(`/chat/rooms/${roomId}/messages`, {
    params: { page },
  });
  return data;
}

/** Xabar yuborish (REST — WebSocket ulanmagan holat uchun zaxira). */
export async function sendMessage(roomId: string, text: string): Promise<ChatMessage> {
  const { data } = await api.post<ChatMessage>(`/chat/rooms/${roomId}/messages`, { text });
  return data;
}

/** Boshqa ishtirokchi xabarlarini o'qilgan deb belgilash. */
export async function markRead(roomId: string): Promise<{ updated: number }> {
  const { data } = await api.post<{ updated: number }>(`/chat/rooms/${roomId}/read`);
  return data;
}
