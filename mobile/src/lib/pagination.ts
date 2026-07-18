/**
 * DRF PageNumberPagination bilan ishlash uchun yordamchilar.
 * Backend `next` maydonida to'liq URL qaytaradi (masalan,
 * "https://api.example.uz/cars?page=3&lat=41.3"); undan keyingi sahifa
 * raqamini ajratib olamiz.
 */

/**
 * `next` URL'idan `page` query paramini o'qiydi.
 * `next` null bo'lsa (oxirgi sahifa) yoki param topilmasa — undefined:
 * useInfiniteQuery uchun "boshqa sahifa yo'q" belgisi.
 */
export function nextPageParam(next: string | null): number | undefined {
  if (!next) return undefined;
  const match = /[?&]page=(\d+)/.exec(next);
  const raw = match?.[1];
  if (!raw) return undefined;
  const page = Number(raw);
  return Number.isFinite(page) && page > 0 ? page : undefined;
}
