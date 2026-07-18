import { api } from './client';
import type { AuthResponse, User } from './types';

/** SMS OTP so'rash. DEBUG rejimida backend `debug_code` qaytaradi. */
export async function requestOtp(phone: string): Promise<{ detail: string; debug_code?: string }> {
  const { data } = await api.post('/auth/request-otp', { phone });
  return data;
}

/** OTP tasdiqlash → access/refresh + user. */
export async function verifyOtp(phone: string, code: string): Promise<AuthResponse> {
  const { data } = await api.post<AuthResponse>('/auth/verify-otp', { phone, code });
  return data;
}

/** Chiqishda refresh tokenni server tomonda bekor qiladi (blacklist). */
export async function logout(refresh: string): Promise<void> {
  await api.post('/auth/logout', { refresh });
}

export async function getMe(): Promise<User> {
  const { data } = await api.get<User>('/auth/me');
  return data;
}

export async function updateMe(payload: { full_name: string }): Promise<User> {
  const { data } = await api.patch<User>('/auth/me', payload);
  return data;
}
