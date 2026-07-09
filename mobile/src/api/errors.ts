import axios from 'axios';

import type { ApiErrorBody } from './types';

/**
 * Backendning yagona xato formatini (`{error:{code,message,details}}`) bitta
 * tushunarli Error obyektiga aylantiradi. UI faqat shu bilan ishlaydi.
 */
export class ApiError extends Error {
  readonly code: string;
  readonly status: number | null;
  readonly details: unknown;

  constructor(message: string, code: string, status: number | null, details: unknown) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

function flatten(message: string | string[] | null): string {
  if (Array.isArray(message)) return message.filter(Boolean).join('\n');
  return message ?? 'Xatolik yuz berdi';
}

export function toApiError(err: unknown): ApiError {
  if (err instanceof ApiError) return err;

  if (axios.isAxiosError(err)) {
    const status = err.response?.status ?? null;
    const body = err.response?.data as Partial<ApiErrorBody> | undefined;

    if (body?.error) {
      return new ApiError(
        flatten(body.error.message),
        body.error.code || 'error',
        status,
        body.error.details,
      );
    }
    if (err.code === 'ECONNABORTED') {
      return new ApiError('So\'rov vaqti tugadi. Internetni tekshiring.', 'timeout', null, null);
    }
    if (!err.response) {
      return new ApiError('Serverga ulanib bo\'lmadi. Internetni tekshiring.', 'network', null, null);
    }
    return new ApiError(err.message, 'error', status, null);
  }

  return new ApiError('Kutilmagan xatolik', 'unknown', null, null);
}
