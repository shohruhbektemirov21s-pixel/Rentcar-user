import { formatRatingBadge, formatStars, MAX_RATING } from '@/lib/rating';

describe('formatStars', () => {
  it('renders filled and empty stars for whole ratings', () => {
    expect(formatStars(0)).toBe('☆☆☆☆☆');
    expect(formatStars(1)).toBe('★☆☆☆☆');
    expect(formatStars(3)).toBe('★★★☆☆');
    expect(formatStars(5)).toBe('★★★★★');
  });

  it('rounds fractional ratings (backend avg "4.7" → 5)', () => {
    expect(formatStars(4.7)).toBe('★★★★★');
    expect(formatStars(2.4)).toBe('★★☆☆☆');
    expect(formatStars(2.5)).toBe('★★★☆☆');
  });

  it('clamps out-of-range values', () => {
    expect(formatStars(-1)).toBe('☆☆☆☆☆');
    expect(formatStars(9)).toBe('★★★★★');
  });

  it('always returns exactly MAX_RATING glyphs', () => {
    for (const r of [0, 1.2, 3, 4.9, 7]) {
      expect(formatStars(r)).toHaveLength(MAX_RATING);
    }
  });
});

describe('formatRatingBadge', () => {
  it('is null when rating_avg is null (sharh yo‘q — badge ko‘rsatilmaydi)', () => {
    expect(formatRatingBadge(null, 0)).toBeNull();
  });

  it('is null for empty string too', () => {
    expect(formatRatingBadge('', 0)).toBeNull();
  });

  it('formats avg and count', () => {
    expect(formatRatingBadge('4.7', 12)).toBe('⭐ 4.7 (12)');
    expect(formatRatingBadge('5.0', 1)).toBe('⭐ 5.0 (1)');
  });
});
