/**
 * Reyting ko'rsatish uchun sof yordamchilar (M7.1).
 * UI'siz — jest bilan testlanadi.
 */

export const MAX_RATING = 5;

/** 1–5 baho → "★★★★☆" ko'rinishidagi yulduz qatori (clamp + round). */
export function formatStars(rating: number): string {
  const filled = Math.min(MAX_RATING, Math.max(0, Math.round(rating)));
  return '★'.repeat(filled) + '☆'.repeat(MAX_RATING - filled);
}

/**
 * Car sarlavhasi yonidagi badge matni: "⭐ 4.7 (12)".
 * rating_avg null bo'lsa (sharh yo'q) — null, ya'ni ko'rsatilmaydi.
 */
export function formatRatingBadge(avg: string | null, count: number): string | null {
  if (avg == null || avg === '') return null;
  return `⭐ ${avg} (${count})`;
}
