import { Image } from 'expo-image';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import type { Car } from '@/api/types';
import { formatDistance, formatSom } from '@/lib/format';
import { t } from '@/lib/i18n';
import { isCarBookable } from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';

import { Badge } from './Badge';

const PLACEHOLDER = 'https://placehold.co/600x400/141C2B/64748B?text=RentCar';

export function CarCard({ car, onPress }: { car: Car; onPress: () => void }) {
  const cover = car.photos[0]?.image ?? PLACEHOLDER;
  const distance = formatDistance(car.distance_m);
  const bookable = isCarBookable(car.status);

  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
    >
      <Image source={cover} style={styles.image} contentFit="cover" transition={150} />
      <View style={styles.body}>
        <View style={styles.row}>
          <Text style={styles.title} numberOfLines={1}>
            {car.brand} {car.model}
          </Text>
          <Text style={styles.year}>{car.year}</Text>
        </View>

        <Text style={styles.price}>
          {formatSom(car.price_per_day)}
          <Text style={styles.perDay}>{t.common.perDay}</Text>
        </Text>

        <View style={styles.metaRow}>
          <Text style={styles.meta}>
            {t.car.deposit}: {formatSom(car.effective_deposit)}
          </Text>
          {distance ? <Text style={styles.distance}>· {distance}</Text> : null}
        </View>

        {!bookable ? (
          <View style={styles.badgeRow}>
            <Badge label={t.car.unavailable} tone="danger" />
          </View>
        ) : null}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    overflow: 'hidden',
    marginBottom: spacing.md,
  },
  pressed: { opacity: 0.9 },
  image: { width: '100%', height: 170, backgroundColor: palette.surfaceAlt },
  body: { padding: spacing.md, gap: spacing.xs },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  title: { ...typography.h3, color: palette.text, flex: 1, marginRight: spacing.sm },
  year: { ...typography.caption, color: palette.textMuted },
  price: { ...typography.h3, color: palette.primary },
  perDay: { ...typography.caption, color: palette.textMuted },
  metaRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  meta: { ...typography.caption, color: palette.textMuted },
  distance: { ...typography.caption, color: palette.textFaint },
  badgeRow: { marginTop: spacing.xs },
});
