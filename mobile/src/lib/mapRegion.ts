import type { Car } from '@/api/types';
import type { Coords } from '@/lib/useLocation';

/**
 * Xarita rejimi uchun sof (pure) yordamchilar — react-native-maps'ga
 * bog'lanmagan, shuning uchun jest'da to'g'ridan-to'g'ri testlanadi.
 */

/** Toshkent markazi — joylashuv aniqlanmaganda fallback. */
export const TASHKENT_COORDS: Coords = { lat: 41.311, lng: 69.2797 };

/** Boshlang'ich ko'rinish kengligi (~8-9 km shahar masshtabi). */
export const DEFAULT_MAP_DELTA = 0.08;

export interface MapRegion {
  latitude: number;
  longitude: number;
  latitudeDelta: number;
  longitudeDelta: number;
}

/** User koordinatalari yoki Toshkent fallback'idan boshlang'ich region. */
export function initialMapRegion(coords: Coords | null | undefined): MapRegion {
  const center = coords ?? TASHKENT_COORDS;
  return {
    latitude: center.lat,
    longitude: center.lng,
    latitudeDelta: DEFAULT_MAP_DELTA,
    longitudeDelta: DEFAULT_MAP_DELTA,
  };
}

/** Koordinatasi aniq bo'lgan mashina (marker chizish mumkin). */
export type CarWithCoords = Car & { latitude: number; longitude: number };

/** Faqat xaritada ko'rsatsa bo'ladigan (lat/lng to'liq) mashinalarni qoldiradi. */
export function carsWithCoords(cars: readonly Car[]): CarWithCoords[] {
  return cars.filter(
    (car): car is CarWithCoords => car.latitude !== null && car.longitude !== null,
  );
}
