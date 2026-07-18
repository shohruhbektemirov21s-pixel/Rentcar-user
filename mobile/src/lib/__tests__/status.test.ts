import type {
  BookingStatus,
  CarStatus,
  DepositStatus,
  DisputeStatus,
  DisputeType,
  FuelPolicy,
  PayoutStatus,
} from '@/api/types';
import {
  bookingActions,
  bookingStatusMeta,
  canOpenDispute,
  carStatusMeta,
  depositStatusMeta,
  disputeStatusMeta,
  disputeTypeLabels,
  disputeTypes,
  fuelPolicyLabels,
  isCarBookable,
  ownerEditableStatuses,
  payoutStatusMeta,
} from '@/lib/status';

const BOOKING_STATUSES: BookingStatus[] = [
  'pending',
  'confirmed',
  'active',
  'returned',
  'completed',
  'cancelled',
];

const DEPOSIT_STATUSES: DepositStatus[] = ['none', 'held', 'captured', 'released'];
const DISPUTE_STATUSES: DisputeStatus[] = [
  'pending',
  'resolved_release',
  'resolved_capture',
  'rejected',
];
const CAR_STATUSES: CarStatus[] = ['available', 'rented', 'maintenance', 'hidden'];

describe('status meta maps are exhaustive', () => {
  it('bookingStatusMeta covers every booking status', () => {
    for (const s of BOOKING_STATUSES) {
      expect(bookingStatusMeta[s]?.label).toBeTruthy();
    }
  });

  it('depositStatusMeta covers every deposit status INCLUDING none', () => {
    for (const s of DEPOSIT_STATUSES) {
      expect(depositStatusMeta[s]?.label).toBeTruthy();
    }
    // Regressiya: backend har booking'ni deposit_status=none bilan yaratadi —
    // bu kalit bo'lmasa BookingDetail crash bo'lardi.
    expect(depositStatusMeta.none.tone).toBe('neutral');
  });

  it('disputeStatusMeta covers every dispute status', () => {
    for (const s of DISPUTE_STATUSES) {
      expect(disputeStatusMeta[s]?.label).toBeTruthy();
    }
  });

  it('carStatusMeta covers every car status', () => {
    for (const s of CAR_STATUSES) {
      expect(carStatusMeta[s]?.label).toBeTruthy();
    }
  });

  it('payoutStatusMeta: pending=warning, paid=success (M7.3)', () => {
    const statuses: PayoutStatus[] = ['pending', 'paid'];
    for (const s of statuses) {
      expect(payoutStatusMeta[s]?.label).toBeTruthy();
    }
    expect(payoutStatusMeta.pending.tone).toBe('warning');
    expect(payoutStatusMeta.paid.tone).toBe('success');
  });

  it('dispute type chiplar: 4 tur, deposit birinchi (default) (M7.4)', () => {
    const expected: DisputeType[] = ['deposit', 'damage', 'service', 'other'];
    expect(disputeTypes).toEqual(expected);
    for (const type of expected) {
      expect(disputeTypeLabels[type]).toBeTruthy();
    }
  });

  it('fuelPolicyLabels covers both policies (M7.5)', () => {
    const policies: FuelPolicy[] = ['full_to_full', 'same_level'];
    for (const p of policies) {
      expect(fuelPolicyLabels[p]).toBeTruthy();
    }
  });
});

describe('canOpenDispute', () => {
  it('is true only when completed AND deposit captured', () => {
    expect(canOpenDispute('completed', 'captured')).toBe(true);
  });

  it('is false for other booking statuses', () => {
    expect(canOpenDispute('active', 'captured')).toBe(false);
    expect(canOpenDispute('returned', 'captured')).toBe(false);
  });

  it('is false when deposit not captured', () => {
    expect(canOpenDispute('completed', 'held')).toBe(false);
    expect(canOpenDispute('completed', 'released')).toBe(false);
    expect(canOpenDispute('completed', 'none')).toBe(false);
    expect(canOpenDispute('completed', null)).toBe(false);
    expect(canOpenDispute('completed', undefined)).toBe(false);
  });
});

describe('bookingActions (owner)', () => {
  it('pending → confirm + cancel', () => {
    expect(bookingActions('pending', 'owner')).toEqual({
      confirm: true,
      start: false,
      return: false,
      cancel: true,
      incident: false,
    });
  });

  it('confirmed → start + cancel', () => {
    const a = bookingActions('confirmed', 'owner');
    expect(a.start).toBe(true);
    expect(a.cancel).toBe(true);
    expect(a.confirm).toBe(false);
    expect(a.return).toBe(false);
  });

  it('active → return + incident', () => {
    const a = bookingActions('active', 'owner');
    expect(a.return).toBe(true);
    expect(a.incident).toBe(true);
    expect(a.cancel).toBe(false);
  });

  it('returned → no actions (backend incidentni faqat ACTIVE holatda oladi)', () => {
    const a = bookingActions('returned', 'owner');
    expect(a.incident).toBe(false);
    expect(a.return).toBe(false);
    expect(a.cancel).toBe(false);
  });

  it('completed / cancelled → no actions', () => {
    for (const s of ['completed', 'cancelled'] as BookingStatus[]) {
      expect(bookingActions(s, 'owner')).toEqual({
        confirm: false,
        start: false,
        return: false,
        cancel: false,
        incident: false,
      });
    }
  });
});

describe('bookingActions (renter)', () => {
  // Regressiya (audit H1-mobil): renter faqat cancel ko'radi — confirm/start/
  // return/incident tugmalari backend'da 403 bilan tugaydigan "o'lik" tugmalar edi.
  it("renter cancel qila oladi (pending/confirmed), boshqa amal ko'rinmaydi", () => {
    for (const s of BOOKING_STATUSES) {
      const a = bookingActions(s, 'renter');
      expect(a.confirm).toBe(false);
      expect(a.start).toBe(false);
      expect(a.return).toBe(false);
      expect(a.incident).toBe(false);
      expect(a.cancel).toBe(s === 'pending' || s === 'confirmed');
    }
  });
});

describe('car helpers', () => {
  it('isCarBookable true only for available', () => {
    expect(isCarBookable('available')).toBe(true);
    expect(isCarBookable('rented')).toBe(false);
    expect(isCarBookable('maintenance')).toBe(false);
    expect(isCarBookable('hidden')).toBe(false);
  });

  it('ownerEditableStatuses excludes rented', () => {
    expect(ownerEditableStatuses).not.toContain('rented');
    expect(ownerEditableStatuses).toEqual(['available', 'maintenance', 'hidden']);
  });
});
