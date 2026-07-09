import { t } from './i18n';

/**
 * Backend pul maydonlarini DRF DecimalField sifatida STRING qaytaradi
 * ("150000.00"). Ularni hech qachon parseFloat qilib aniqlikni yo'qotmaymiz —
 * faqat ko'rsatish uchun formatlaymiz.
 */
export function formatMoney(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—';
  const num = typeof value === 'string' ? Number(value) : value;
  if (Number.isNaN(num)) return String(value);
  // Butun so'mlar — tiyin ko'rsatmaymiz.
  const rounded = Math.round(num);
  return rounded.toLocaleString('ru-RU').replace(/,/g, ' ');
}

export function formatSom(value: string | number | null | undefined): string {
  return `${formatMoney(value)} ${t.common.somm}`;
}

/** Masofa (metr) → odam o'qiy oladigan ko'rinish. */
export function formatDistance(meters: number | null | undefined): string | null {
  if (meters === null || meters === undefined) return null;
  if (meters < 1000) return `${Math.round(meters)} ${t.common.m}`;
  return `${(meters / 1000).toFixed(1)} ${t.common.km}`;
}

/** "YYYY-MM-DD" → "08.07.2026" */
export function formatDate(iso: string): string {
  const [y, m, d] = iso.split('T')[0]!.split('-');
  if (!y || !m || !d) return iso;
  return `${d}.${m}.${y}`;
}

/** Kunlar sonini so'z bilan. */
export function formatDays(n: number): string {
  return `${n} ${t.common.days}`;
}

/** +998901234567 → +998 90 123 45 67 */
export function formatPhone(phone: string): string {
  const m = phone.match(/^\+998(\d{2})(\d{3})(\d{2})(\d{2})$/);
  if (!m) return phone;
  return `+998 ${m[1]} ${m[2]} ${m[3]} ${m[4]}`;
}

/** Faqat raqamlarni qoldirib, +998XXXXXXXXX ga normallashtiradi. */
export function normalizePhone(input: string): string {
  const digits = input.replace(/\D/g, '');
  const withCode = digits.startsWith('998') ? digits : `998${digits}`;
  return `+${withCode.slice(0, 12)}`;
}

export function isValidUzPhone(phone: string): boolean {
  return /^\+998\d{9}$/.test(phone);
}
