import { olderPageParam } from '@/features/chat/queries';

describe('olderPageParam', () => {
  it('null (eng eski sahifa) → undefined', () => {
    expect(olderPageParam(null)).toBeUndefined();
  });

  it('`page` parametrli previous URL\'dan raqamni ajratadi', () => {
    expect(olderPageParam('http://api.local/chat/rooms/r1/messages?page=3')).toBe(3);
    expect(
      olderPageParam('http://api.local/chat/rooms/r1/messages?page_size=20&page=12'),
    ).toBe(12);
  });

  it('URL bor, lekin `page` yo\'q → 1 (DRF birinchi sahifadan page=1 ni olib tashlaydi)', () => {
    expect(olderPageParam('http://api.local/chat/rooms/r1/messages')).toBe(1);
    expect(olderPageParam('http://api.local/chat/rooms/r1/messages?page_size=20')).toBe(1);
  });
});
