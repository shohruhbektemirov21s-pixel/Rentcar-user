import type {
  BookingStatus,
  CarStatus,
  DepositStatus,
  DisputeStatus,
  DisputeType,
  FuelPolicy,
  PayoutStatus,
} from '@/api/types';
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

/** E'tiroz turlari — modal chiplar tartibi ham shu (M7.4). */
export const disputeTypes: DisputeType[] = ['deposit', 'damage', 'service', 'other'];

export const disputeTypeLabels: Record<DisputeType, string> = {
  deposit: t.dispute.typeDeposit,
  damage: t.dispute.typeDamage,
  service: t.dispute.typeService,
  other: t.dispute.typeOther,
};

/** Payout holati (M7.3): pending=warning, paid=success. */
export const payoutStatusMeta: Record<PayoutStatus, { label: string; tone: Tone }> = {
  pending: { label: t.payouts.statusPending, tone: 'warning' },
  paid: { label: t.payouts.statusPaid, tone: 'success' },
};

/** Yoqilg'i siyosati nomlari (M7.5). */
export const fuelPolicyLabels: Record<FuelPolicy, string> = {
  full_to_full: t.car.fuelFullToFull,
  same_level: t.car.fuelSameLevel,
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

/** Joriy foydalanuvchining ijaradagi roli. */
export type BookingRole = 'owner' | 'renter';

/**
 * Ijara holati VA rolga qarab foydalanuvchiga ko'rsatiladigan amallar.
 * Backend `services.py` state-machine bilan mos: confirm/start/return/incident —
 * faqat mashina egasi (`_require_owner`), cancel — ikkala tomon.
 * Rolsiz ko'rsatilsa renter 403 oladigan "o'lik" tugmalar chiqib qolardi.
 */
export function bookingActions(
  status: BookingStatus,
  role: BookingRole,
): {
  confirm: boolean;
  start: boolean;
  return: boolean;
  cancel: boolean;
  incident: boolean;
} {
  const isOwner = role === 'owner';
  return {
    confirm: isOwner && status === 'pending',
    start: isOwner && status === 'confirmed',
    return: isOwner && status === 'active',
    cancel: status === 'pending' || status === 'confirmed',
    // Backend incidentni faqat ACTIVE'da qabul qiladi ('returned' hech qachon
    // berilmaydigan o'lik holat — unga tugma chiqarish 403 bilan tugaydi).
    incident: isOwner && status === 'active',
  };
}
