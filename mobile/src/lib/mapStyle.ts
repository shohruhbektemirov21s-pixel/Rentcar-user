import type { MapStyleElement } from 'react-native-maps';

import { palette } from '@/lib/theme';

/**
 * Google Maps dark uslubi — ilova palitrasi ohangida (bg/surface/border).
 * Faqat Android/Google Maps'da qo'llanadi (`customMapStyle`); iOS Apple Maps
 * bu prop'ni e'tiborsiz qoldiradi — bu normal (kontrakt §M7.7).
 */
export const darkMapStyle: MapStyleElement[] = [
  { elementType: 'geometry', stylers: [{ color: palette.surface }] },
  { elementType: 'labels.text.fill', stylers: [{ color: palette.textMuted }] },
  { elementType: 'labels.text.stroke', stylers: [{ color: palette.bg }] },
  { elementType: 'labels.icon', stylers: [{ visibility: 'off' }] },
  {
    featureType: 'administrative',
    elementType: 'geometry.stroke',
    stylers: [{ color: palette.border }],
  },
  {
    featureType: 'landscape',
    elementType: 'geometry',
    stylers: [{ color: palette.surface }],
  },
  {
    featureType: 'poi',
    elementType: 'geometry',
    stylers: [{ color: palette.surfaceAlt }],
  },
  {
    featureType: 'poi',
    elementType: 'labels.text.fill',
    stylers: [{ color: palette.textFaint }],
  },
  {
    featureType: 'road',
    elementType: 'geometry',
    stylers: [{ color: palette.surfaceAlt }],
  },
  {
    featureType: 'road',
    elementType: 'geometry.stroke',
    stylers: [{ color: palette.border }],
  },
  {
    featureType: 'road',
    elementType: 'labels.text.fill',
    stylers: [{ color: palette.textFaint }],
  },
  {
    featureType: 'transit',
    elementType: 'geometry',
    stylers: [{ color: palette.surfaceAlt }],
  },
  {
    featureType: 'water',
    elementType: 'geometry',
    stylers: [{ color: palette.bg }],
  },
  {
    featureType: 'water',
    elementType: 'labels.text.fill',
    stylers: [{ color: palette.textFaint }],
  },
];
