/**
 * Yagona dizayn tokenlari. Butun ilova shu yerdan rang/masofa/shrift oladi —
 * hech qayerda "sehrli" qiymat bo'lmasin.
 */
export const palette = {
  bg: '#0B1220',
  surface: '#141C2B',
  surfaceAlt: '#1C2739',
  border: '#26324A',
  primary: '#3B82F6',
  primaryPressed: '#2563EB',
  text: '#F1F5F9',
  textMuted: '#94A3B8',
  textFaint: '#64748B',
  success: '#22C55E',
  warning: '#F59E0B',
  danger: '#EF4444',
  onPrimary: '#FFFFFF',
} as const;

export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
} as const;

export const radius = {
  sm: 8,
  md: 12,
  lg: 16,
  pill: 999,
} as const;

export const typography = {
  h1: { fontSize: 28, fontWeight: '700' as const },
  h2: { fontSize: 22, fontWeight: '700' as const },
  h3: { fontSize: 18, fontWeight: '600' as const },
  body: { fontSize: 15, fontWeight: '400' as const },
  bodyBold: { fontSize: 15, fontWeight: '600' as const },
  caption: { fontSize: 13, fontWeight: '400' as const },
  tiny: { fontSize: 11, fontWeight: '500' as const },
} as const;

export const theme = { palette, spacing, radius, typography } as const;
export type Theme = typeof theme;
