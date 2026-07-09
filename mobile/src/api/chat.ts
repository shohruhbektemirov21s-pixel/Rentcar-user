import { api } from './client';
import type { ChatMessage, ChatRoom, Paginated } from './types';

export async function listRooms(): Promise<Paginated<ChatRoom>> {
  const { data } = await api.get<Paginated<ChatRoom>>('/chat/rooms');
  return data;
}

/** Booking uchun chat xonasini get-or-create. */
export async function openRoom(bookingId: string): Promise<ChatRoom> {
  const { data } = await api.post<ChatRoom>('/chat/rooms', { booking: bookingId });
  return data;
}

export async function listMessages(roomId: string): Promise<Paginated<ChatMessage>> {
  const { data } = await api.get<Paginated<ChatMessage>>(`/chat/rooms/${roomId}/messages`);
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
