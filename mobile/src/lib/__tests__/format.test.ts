import {
  formatDate,
  formatDays,
  formatDistance,
  formatMoney,
  formatPhone,
  formatSom,
  isValidUzPhone,
  normalizePhone,
} from '@/lib/format';

// toLocaleString('ru-RU') guruh ajratgichi ICU'ga qarab NBSP ( ) yoki
// NNBSP ( ) bo'lishi mumkin — mantiq emas, shuning uchun oddiy bo'shliqqa
// normallashtiramiz.
const ws = (s: string) => s.replace(/[  ]/g, ' ');

describe('formatMoney', () => {
  it('formats integer soms with space thousands separator', () => {
    expect(ws(formatMoney('150000.00'))).toBe('150 000');
    expect(ws(formatMoney(1234567))).toBe('1 234 567');
  });

  it('rounds tiyin (no fractional display)', () => {
    expect(ws(formatMoney('99999.99'))).toBe('100 000');
    expect(formatMoney('100.4')).toBe('100');
  });

  it('returns em dash for empty / nullish', () => {
    expect(formatMoney(null)).toBe('—');
    expect(formatMoney(undefined)).toBe('—');
    expect(formatMoney('')).toBe('—');
  });

  it('returns raw string for non-numeric', () => {
    expect(formatMoney('abc')).toBe('abc');
  });
});

describe('formatSom', () => {
  it('appends som suffix', () => {
    expect(ws(formatSom('5000'))).toMatch(/^5 000 /);
  });
});

describe('formatDistance', () => {
  it('shows meters below 1km', () => {
    expect(formatDistance(500)).toMatch(/^500 /);
    expect(formatDistance(999)).toMatch(/^999 /);
  });

  it('shows kilometers with one decimal at/above 1km', () => {
    expect(formatDistance(1500)).toMatch(/^1\.5 /);
    expect(formatDistance(2000)).toMatch(/^2\.0 /);
  });

  it('returns null for nullish input', () => {
    expect(formatDistance(null)).toBeNull();
    expect(formatDistance(undefined)).toBeNull();
  });
});

describe('formatDate', () => {
  it('converts ISO date to dd.mm.yyyy', () => {
    expect(formatDate('2026-07-08')).toBe('08.07.2026');
  });

  it('strips time component', () => {
    expect(formatDate('2026-12-31T10:20:30Z')).toBe('31.12.2026');
  });

  it('returns input unchanged when it lacks 3 date parts', () => {
    // Uch qismga bo'linmagan (tire yo'q) — guard ishga tushadi va input qaytadi.
    expect(formatDate('garbage')).toBe('garbage');
  });
});

describe('formatDays', () => {
  it('appends day suffix', () => {
    expect(formatDays(3)).toMatch(/^3 /);
  });
});

describe('formatPhone', () => {
  it('groups a valid uz number', () => {
    expect(formatPhone('+998901234567')).toBe('+998 90 123 45 67');
  });

  it('returns input unchanged when it does not match', () => {
    expect(formatPhone('12345')).toBe('12345');
  });
});

describe('normalizePhone', () => {
  it('adds country code when missing', () => {
    expect(normalizePhone('901234567')).toBe('+998901234567');
  });

  it('keeps existing 998 prefix', () => {
    expect(normalizePhone('998901234567')).toBe('+998901234567');
  });

  it('strips non-digits and formatting', () => {
    expect(normalizePhone('+998 90 123 45 67')).toBe('+998901234567');
  });

  it('caps at 12 digits', () => {
    expect(normalizePhone('9989012345670000')).toBe('+998901234567');
  });
});

describe('isValidUzPhone', () => {
  it('accepts +998 followed by 9 digits', () => {
    expect(isValidUzPhone('+998901234567')).toBe(true);
  });

  it('rejects malformed numbers', () => {
    expect(isValidUzPhone('998901234567')).toBe(false);
    expect(isValidUzPhone('+99890123456')).toBe(false);
    expect(isValidUzPhone('+9989012345678')).toBe(false);
  });
});
