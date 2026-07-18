/**
 * refreshAccessToken — rotatsiya va single-flight testlari.
 *
 * Backend SimpleJWT ROTATE_REFRESH_TOKENS + BLACKLIST_AFTER_ROTATION bilan
 * ishlaydi: har refresh javobida YANGI refresh keladi, eskisi blacklist'ga
 * tushadi. Shu ikki xatti-harakat regressiyasi foydalanuvchini har ~1 soatda
 * majburiy logout qilardi.
 */
import axios from 'axios';

import { refreshAccessToken } from '@/api/client';
import { loadTokens, saveAccessToken, saveTokens } from '@/api/storage';

jest.mock('axios', () => ({
  __esModule: true,
  default: {
    create: jest.fn(() => ({
      interceptors: { request: { use: jest.fn() }, response: { use: jest.fn() } },
    })),
    post: jest.fn(),
  },
}));

jest.mock('@/api/storage', () => ({
  loadTokens: jest.fn(),
  saveTokens: jest.fn(),
  saveAccessToken: jest.fn(),
  clearTokens: jest.fn(),
}));

jest.mock('@/lib/config', () => ({
  API_URL: 'http://test.local/api',
  REQUEST_TIMEOUT_MS: 1000,
}));

const mockPost = axios.post as jest.Mock;
const mockLoadTokens = loadTokens as jest.Mock;

beforeEach(() => {
  jest.clearAllMocks();
  mockLoadTokens.mockResolvedValue({ access: 'old-access', refresh: 'old-refresh' });
});

it('rotatsiyada yangi refresh token ham saqlanadi', async () => {
  mockPost.mockResolvedValue({ data: { access: 'new-access', refresh: 'new-refresh' } });

  await expect(refreshAccessToken()).resolves.toBe('new-access');

  expect(saveTokens).toHaveBeenCalledWith({ access: 'new-access', refresh: 'new-refresh' });
  expect(saveAccessToken).not.toHaveBeenCalled();
});

it('rotatsiyasiz javobda faqat access yangilanadi', async () => {
  mockPost.mockResolvedValue({ data: { access: 'new-access' } });

  await expect(refreshAccessToken()).resolves.toBe('new-access');

  expect(saveAccessToken).toHaveBeenCalledWith('new-access');
  expect(saveTokens).not.toHaveBeenCalled();
});

it('parallel chaqiruvlar bitta refresh so‘rovini bo‘lishadi (single-flight)', async () => {
  let resolvePost!: (v: unknown) => void;
  mockPost.mockReturnValue(new Promise((resolve) => (resolvePost = resolve)));

  const p1 = refreshAccessToken(); // HTTP interceptor
  const p2 = refreshAccessToken(); // WS 4401 handler

  resolvePost({ data: { access: 'new-access', refresh: 'new-refresh' } });
  await expect(Promise.all([p1, p2])).resolves.toEqual(['new-access', 'new-access']);
  expect(mockPost).toHaveBeenCalledTimes(1); // rotatsiyada 2-si 401 bo'lardi

  // Yakunlangach keyingi chaqiruv yangi so'rov ochadi (flight qayta tiklanadi).
  mockPost.mockResolvedValue({ data: { access: 'a3' } });
  await expect(refreshAccessToken()).resolves.toBe('a3');
  expect(mockPost).toHaveBeenCalledTimes(2);
});

it('refresh yo‘q bo‘lsa yoki so‘rov yiqilsa null qaytadi', async () => {
  mockLoadTokens.mockResolvedValueOnce(null);
  await expect(refreshAccessToken()).resolves.toBeNull();

  mockPost.mockRejectedValue(new Error('network'));
  await expect(refreshAccessToken()).resolves.toBeNull();
});
