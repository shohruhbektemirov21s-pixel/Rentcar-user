import { addDays, formatHuman, startOfToday, toISODate } from '@/lib/dates';

describe('startOfToday', () => {
  it('zeroes the time component', () => {
    const d = startOfToday();
    expect(d.getHours()).toBe(0);
    expect(d.getMinutes()).toBe(0);
    expect(d.getSeconds()).toBe(0);
    expect(d.getMilliseconds()).toBe(0);
  });
});

describe('addDays', () => {
  it('adds positive days without mutating the input', () => {
    const base = new Date('2026-07-08T00:00:00');
    const next = addDays(base, 3);
    expect(toISODate(next)).toBe('2026-07-11');
    expect(toISODate(base)).toBe('2026-07-08'); // input unchanged
  });

  it('handles month rollover', () => {
    expect(toISODate(addDays(new Date('2026-01-30T00:00:00'), 3))).toBe('2026-02-02');
  });

  it('supports negative offsets', () => {
    expect(toISODate(addDays(new Date('2026-07-08T00:00:00'), -1))).toBe('2026-07-07');
  });
});

describe('toISODate', () => {
  it('pads month and day', () => {
    expect(toISODate(new Date('2026-03-05T12:00:00'))).toBe('2026-03-05');
  });
});

describe('formatHuman', () => {
  it('renders dd.mm.yyyy', () => {
    expect(formatHuman(new Date('2026-07-08T00:00:00'))).toBe('08.07.2026');
  });
});
