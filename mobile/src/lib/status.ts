import type { BookingStatus, CarStatus, DepositStatus, DisputeStatus } from '@/api/types';
import { t } from './i18n';

type Tone = 'neutral' | 'success' | 'warning' | 'danger' | 'info';

export const bookingStatusMeta: Record<BookingStatus, { label: string; tone: Tone }> = {
  pending: { label: t.status.pending, tone: 'warning' },
  confirmed: { label: t.status.confirmed, tone: 'info' },
  active: { label: t.status.active, tone: 'success' },
  returned: { label: t.status.returned, tone: 'neutral' },
  completed: { label: t.status.completed, tone: 'success' },
  cancelled: { label: t.status.cancelled, tone: 'danger' },
};

export const depositStatusMeta: Record<DepositStatus, { label: string; tone: Tone }> = {
  none: { label: t.deposit.none, tone: 'neutral' },
  held: { label: t.deposit.held, tone: 'warning' },
  captured: { label: t.deposit.captured, tone: 'danger' },
  released: { label: t.deposit.released, tone: 'success' },
};

export const disputeStatusMeta: Record<DisputeStatus, { label: string; tone: Tone }> = {
  pending: { label: t.dispute.statusPending, tone: 'warning' },
  resolved_release: { label: t.dispute.statusReleased, tone: 'success' },
  resolved_capture: { label: t.dispute.statusCapture, tone: 'info' },
  rejected: { label: t.dispute.statusRejected, tone: 'danger' },
};

/** Ijarachi e'tiroz bildira oladimi: ijara yakunlangan + zalog ushlangan bo'lsa. */
export function canOpenDispute(
  status: BookingStatus,
  depositStatus: DepositStatus | null | undefined,
): boolean {
  return status === 'completed' && depositStatus === 'captured';
}

export function isCarBookable(status: CarStatus): boolean {
  return status === 'available';
}

export const carStatusMeta: Record<CarStatus, { label: string; tone: Tone }> = {
  available: { label: t.carStatus.available, tone: 'success' },
  rented: { label: t.carStatus.rented, tone: 'info' },
  maintenance: { label: t.carStatus.maintenance, tone: 'warning' },
  hidden: { label: t.carStatus.hidden, tone: 'neutral' },
};

/** Owner qo'lda o'zgartira oladigan statuslar (ijaradagi mashinani qo'lda o'zgartirmaydi). */
export const ownerEditableStatuses: CarStatus[] = ['available', 'maintenance', 'hidden'];

/**
 * Ijara holatiga qarab foydalanuvchiga ko'rsatiladigan amallar.
 * Backend `services.py` state-machine bilan mos: pending→confirm/cancel,
 * confirmed→start/cancel, active→return/incident.
 */
export function bookingActions(status: BookingStatus): {
  confirm: boolean;
  start: boolean;
  return: boolean;
  cancel: boolean;
  incident: boolean;
} {
  return {
    confirm: status === 'pending',
    start: status === 'confirmed',
    return: status === 'active',
    cancel: status === 'pending' || status === 'confirmed',
    incident: status === 'active' || status === 'returned',
  };
}
