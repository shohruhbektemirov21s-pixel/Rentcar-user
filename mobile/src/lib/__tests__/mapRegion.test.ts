import type { Car } from '@/api/types';
import {
  carsWithCoords,
  DEFAULT_MAP_DELTA,
  initialMapRegion,
  TASHKENT_COORDS,
} from '@/lib/mapRegion';

function makeCar(overrides: Partial<Car> = {}): Car {
  return {
    id: 'car-1',
    owner: { id: 'u-1', full_name: 'Test Egasi', phone: '+998901234567' },
    brand: 'Chevrolet',
    model: 'Malibu',
    year: 2022,
    plate_number: '01 A 123 BC',
    price_per_day: '500000.00',
    deposit_amount: null,
    effective_deposit: '150000.00',
    latitude: 41.32,
    longitude: 69.28,
    address: 'Toshkent',
    description: '',
    status: 'available',
    photos: [],
    distance_m: null,
    rating_avg: null,
    rating_count: 0,
    km_limit_per_day: null,
    fuel_policy: 'full_to_full',
    tech_passport_no: '',
    created_at: '2026-07-01T00:00:00Z',
    ...overrides,
  };
}

describe('initialMapRegion', () => {
  it('user koordinatalari bo`lsa — shulardan region quradi', () => {
    const region = initialMapRegion({ lat: 40.1, lng: 65.4 });
    expect(region).toEqual({
      latitude: 40.1,
      longitude: 65.4,
      latitudeDelta: DEFAULT_MAP_DELTA,
      longitudeDelta: DEFAULT_MAP_DELTA,
    });
  });

  it('koordinata null bo`lsa — Toshkent fallback', () => {
    const region = initialMapRegion(null);
    expect(region.latitude).toBe(TASHKENT_COORDS.lat);
    expect(region.longitude).toBe(TASHKENT_COORDS.lng);
  });

  it('undefined ham fallback`ga tushadi', () => {
    const region = initialMapRegion(undefined);
    expect(region.latitude).toBe(41.311);
    expect(region.longitude).toBe(69.2797);
  });

  it('delta ~0.08 (kontrakt §M7.7)', () => {
    expect(DEFAULT_MAP_DELTA).toBeCloseTo(0.08);
    const region = initialMapRegion(null);
    expect(region.latitudeDelta).toBe(DEFAULT_MAP_DELTA);
    expect(region.longitudeDelta).toBe(DEFAULT_MAP_DELTA);
  });
});

describe('carsWithCoords', () => {
  it('koordinatasi to`liq mashinalarni qoldiradi', () => {
    const cars = [
      makeCar({ id: 'a' }),
      makeCar({ id: 'b', latitude: null }),
      makeCar({ id: 'c', longitude: null }),
      makeCar({ id: 'd', latitude: null, longitude: null }),
      makeCar({ id: 'e', latitude: 41.0, longitude: 69.0 }),
    ];
    const result = carsWithCoords(cars);
    expect(result.map((c) => c.id)).toEqual(['a', 'e']);
  });

  it('natija tipi torlashtirilgan — latitude/longitude number', () => {
    const [first] = carsWithCoords([makeCar()]);
    expect(typeof first!.latitude).toBe('number');
    expect(typeof first!.longitude).toBe('number');
  });

  it('bo`sh ro`yxat → bo`sh natija', () => {
    expect(carsWithCoords([])).toEqual([]);
  });

  it('0 koordinatani null deb hisoblamaydi (falsy tuzoq)', () => {
    const result = carsWithCoords([makeCar({ latitude: 0, longitude: 0 })]);
    expect(result).toHaveLength(1);
  });
});
