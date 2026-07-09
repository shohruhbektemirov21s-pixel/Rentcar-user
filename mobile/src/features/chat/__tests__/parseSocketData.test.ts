import { parseSocketData } from '@/features/chat/useChatSocket';

describe('parseSocketData', () => {
  it('parses a message event', () => {
    const raw = JSON.stringify({
      type: 'message',
      message: { id: 'm1', room: 'r1', sender: 's1', text: 'hi', is_read: false },
    });
    const result = parseSocketData(raw);
    expect(result).toEqual({
      type: 'message',
      message: { id: 'm1', room: 'r1', sender: 's1', text: 'hi', is_read: false },
    });
  });

  it('parses a read event', () => {
    const raw = JSON.stringify({ type: 'read', by: 'user-9' });
    expect(parseSocketData(raw)).toEqual({ type: 'read', by: 'user-9' });
  });

  it('returns null for non-string input', () => {
    expect(parseSocketData({ type: 'read', by: 'x' })).toBeNull();
    expect(parseSocketData(null)).toBeNull();
    expect(parseSocketData(42)).toBeNull();
  });

  it('returns null for invalid JSON', () => {
    expect(parseSocketData('{not json')).toBeNull();
  });

  it('returns null for unknown event type', () => {
    expect(parseSocketData(JSON.stringify({ type: 'typing', by: 'x' }))).toBeNull();
  });

  it('returns null when message payload is missing/invalid', () => {
    expect(parseSocketData(JSON.stringify({ type: 'message' }))).toBeNull();
    expect(parseSocketData(JSON.stringify({ type: 'message', message: 'nope' }))).toBeNull();
  });

  it('returns null when read event has non-string "by"', () => {
    expect(parseSocketData(JSON.stringify({ type: 'read', by: 123 }))).toBeNull();
  });

  it('returns null for a JSON primitive or array', () => {
    expect(parseSocketData(JSON.stringify('just a string'))).toBeNull();
    expect(parseSocketData(JSON.stringify([1, 2, 3]))).toBeNull();
  });
});
