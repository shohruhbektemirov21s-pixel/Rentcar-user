/**
 * Inspeksiya (topshirish/qaytarish rasmlari) sof mantig'i (M7.2).
 * Slot metadata va faza-status mosligi — UI'siz, jest bilan testlanadi.
 */
import type { BookingStatus, InspectionPhase, InspectionPhoto } from '@/api/types';

import { t } from './i18n';

/** Kontrakt bo'yicha 6 slot: old, orqa, chap, o'ng, salon, odometr. */
export const INSPECTION_SLOTS = [1, 2, 3, 4, 5, 6] as const;
export type InspectionSlot = (typeof INSPECTION_SLOTS)[number];

/** Odometr sloti — unga ixtiyoriy km ko'rsatkichi biriktiriladi. */
export const ODOMETER_SLOT = 6;

export function isOdometerSlot(slot: number): boolean {
  return slot === ODOMETER_SLOT;
}

/** Slot raqami → o'zbekcha nom (i18n'dan). */
export function slotLabel(slot: number): string {
  return t.inspection.slotNames[slot - 1] ?? String(slot);
}

/**
 * Booking holatiga mos inspeksiya fazasi:
 * confirmed → 'pre' (topshirishdan oldin), active → 'post' (qaytarishda),
 * boshqa holatlarda rasm yuklash ochilmaydi (null).
 */
export function inspectionPhaseForStatus(status: BookingStatus): InspectionPhase | null {
  if (status === 'confirmed') return 'pre';
  if (status === 'active') return 'post';
  return null;
}

/** Berilgan (phase, slot) uchun yuklangan rasmni topadi. */
export function photoForSlot(
  photos: InspectionPhoto[] | undefined,
  phase: InspectionPhase,
  slot: number,
): InspectionPhoto | undefined {
  return photos?.find((p) => p.phase === phase && p.slot === slot);
}
