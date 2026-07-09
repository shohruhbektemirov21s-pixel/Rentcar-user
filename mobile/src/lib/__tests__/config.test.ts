import { chatSocketUrl, toWsBase } from '@/lib/config';

describe('toWsBase', () => {
  it('http → ws', () => {
    expect(toWsBase('http://localhost:8000/api')).toBe('ws://localhost:8000');
  });

  it('https → wss', () => {
    expect(toWsBase('https://api.example.com/api')).toBe('wss://api.example.com');
  });

  it('strips only a trailing /api segment', () => {
    expect(toWsBase('https://host/api')).toBe('wss://host');
    // "/api" ichkarida bo'lsa (oxirida emas) — o'zgarmaydi.
    expect(toWsBase('https://host/apixyz')).toBe('wss://host/apixyz');
  });

  it('keeps host when there is no /api suffix', () => {
    expect(toWsBase('http://10.0.2.2:8000')).toBe('ws://10.0.2.2:8000');
  });
});

describe('chatSocketUrl', () => {
  it('builds ws path with encoded token query param', () => {
    const url = chatSocketUrl('room-123', 'ab.cd/ef');
    expect(url).toContain('/ws/chat/room-123/?token=');
    // Token URL-kodlanadi ("/" → %2F).
    expect(url.endsWith('token=ab.cd%2Fef')).toBe(true);
  });

  it('starts with ws or wss scheme', () => {
    expect(chatSocketUrl('r', 't')).toMatch(/^wss?:\/\//);
  });
});
