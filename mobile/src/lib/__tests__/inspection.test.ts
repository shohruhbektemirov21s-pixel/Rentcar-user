import type { BookingStatus, InspectionPhoto } from '@/api/types';
import {
  INSPECTION_SLOTS,
  inspectionPhaseForStatus,
  isOdometerSlot,
  ODOMETER_SLOT,
  photoForSlot,
  slotLabel,
} from '@/lib/inspection';

function makePhoto(overrides: Partial<InspectionPhoto>): InspectionPhoto {
  return {
    id: 'p1',
    phase: 'pre',
    slot: 1,
    image_url: 'https://example.com/1.jpg',
    odometer_km: null,
    uploaded_by: 'u1',
    created_at: '2026-07-10T00:00:00Z',
    ...overrides,
  };
}

describe('inspection slots', () => {
  it('kontrakt bo‘yicha aynan 6 ta slot', () => {
    expect(INSPECTION_SLOTS).toEqual([1, 2, 3, 4, 5, 6]);
  });

  it('har bir slotning o‘zbekcha nomi bor', () => {
    for (const slot of INSPECTION_SLOTS) {
      expect(slotLabel(slot)).toBeTruthy();
      expect(slotLabel(slot)).not.toBe(String(slot));
    }
  });

  it('noma’lum slot raqamga tushib qoladi (crash yo‘q)', () => {
    expect(slotLabel(9)).toBe('9');
  });

  it('faqat 6-slot odometr', () => {
    expect(ODOMETER_SLOT).toBe(6);
    expect(isOdometerSlot(6)).toBe(true);
    for (const slot of [1, 2, 3, 4, 5]) {
      expect(isOdometerSlot(slot)).toBe(false);
    }
  });
});

describe('inspectionPhaseForStatus', () => {
  it('confirmed → pre (topshirishdan oldin)', () => {
    expect(inspectionPhaseForStatus('confirmed')).toBe('pre');
  });

  it('active → post (qaytarishda)', () => {
    expect(inspectionPhaseForStatus('active')).toBe('post');
  });

  it('boshqa statuslarda bo‘lim ochilmaydi', () => {
    const others: BookingStatus[] = ['pending', 'returned', 'completed', 'cancelled'];
    for (const s of others) {
      expect(inspectionPhaseForStatus(s)).toBeNull();
    }
  });
});

describe('photoForSlot', () => {
  const photos = [
    makePhoto({ id: 'a', phase: 'pre', slot: 1 }),
    makePhoto({ id: 'b', phase: 'pre', slot: 6, odometer_km: 45000 }),
    makePhoto({ id: 'c', phase: 'post', slot: 1 }),
  ];

  it('faza va slot bo‘yicha to‘g‘ri rasmni topadi', () => {
    expect(photoForSlot(photos, 'pre', 1)?.id).toBe('a');
    expect(photoForSlot(photos, 'post', 1)?.id).toBe('c');
    expect(photoForSlot(photos, 'pre', 6)?.odometer_km).toBe(45000);
  });

  it('mos rasm bo‘lmasa undefined', () => {
    expect(photoForSlot(photos, 'post', 2)).toBeUndefined();
    expect(photoForSlot(undefined, 'pre', 1)).toBeUndefined();
    expect(photoForSlot([], 'pre', 1)).toBeUndefined();
  });
});
