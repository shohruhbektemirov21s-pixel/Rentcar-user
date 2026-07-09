import { Image } from 'expo-image';
import {
  Dimensions,
  Linking,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { ErrorView, Loading } from '@/components/StateViews';
import { useCar } from '@/features/cars/queries';
import { formatPhone, formatSom } from '@/lib/format';
import { t } from '@/lib/i18n';
import { isCarBookable } from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';
import { useAuthStore } from '@/store/authStore';

const { width } = Dimensions.get('window');
const PLACEHOLDER = 'https://placehold.co/800x500/141C2B/64748B?text=RentCar';

export function CarDetailScreen({ route, navigation }: RootStackScreenProps<'CarDetail'>) {
  const { carId } = route.params;
  const query = useCar(carId);
  const canRent = useAuthStore((s) => s.user?.can_rent ?? false);

  if (query.isLoading) return <Loading />;
  if (query.isError || !query.data) {
    return <ErrorView error={query.error} onRetry={() => query.refetch()} />;
  }

  const car = query.data;
  const photos = car.photos.length ? car.photos.map((p) => p.image) : [PLACEHOLDER];
  const bookable = isCarBookable(car.status);

  const onBook = () => {
    if (!canRent) {
      navigation.navigate('Kyc');
      return;
    }
    navigation.navigate('CreateBooking', { carId: car.id });
  };

  return (
    <View style={styles.container}>
      <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={styles.scroll}>
        <ScrollView
          horizontal
          pagingEnabled
          showsHorizontalScrollIndicator={false}
          style={styles.gallery}
        >
          {photos.map((uri, i) => (
            <Image key={i} source={uri} style={styles.photo} contentFit="cover" transition={150} />
          ))}
        </ScrollView>

        <View style={styles.body}>
          <View style={styles.titleRow}>
            <Text style={styles.title}>
              {car.brand} {car.model}
            </Text>
            <Text style={styles.year}>{car.year}</Text>
          </View>

          {!bookable ? <Badge label={t.car.unavailable} tone="danger" /> : null}

          <Text style={styles.price}>
            {formatSom(car.price_per_day)}
            <Text style={styles.perDay}>{t.common.perDay}</Text>
          </Text>

          <View style={styles.card}>
            <Row label={t.car.deposit} value={formatSom(car.effective_deposit)} />
            <Row label={t.car.plate} value={car.plate_number} />
            <Row label={t.car.year} value={String(car.year)} />
            {car.address ? <Row label="Manzil" value={car.address} /> : null}
          </View>

          {car.description ? (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>{t.car.description}</Text>
              <Text style={styles.description}>{car.description}</Text>
            </View>
          ) : null}

          <View style={styles.card}>
            <Text style={styles.sectionTitle}>{t.car.owner}</Text>
            <Text style={styles.ownerName}>{car.owner.full_name || '—'}</Text>
            <Text
              style={styles.ownerPhone}
              onPress={() => Linking.openURL(`tel:${car.owner.phone}`)}
            >
              {formatPhone(car.owner.phone)}
            </Text>
          </View>
        </View>
      </ScrollView>

      <View style={styles.footer}>
        {!canRent ? <Text style={styles.footerHint}>{t.booking.verifyRequired}</Text> : null}
        <Button
          title={canRent ? t.car.book : t.booking.goVerify}
          onPress={onBook}
          disabled={!bookable}
        />
      </View>
    </View>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={styles.rowValue}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  scroll: { paddingBottom: spacing.xxl },
  gallery: { height: width * 0.68 },
  photo: { width, height: width * 0.68, backgroundColor: palette.surfaceAlt },
  body: { padding: spacing.lg, gap: spacing.md },
  titleRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-end' },
  title: { ...typography.h1, color: palette.text, flex: 1 },
  year: { ...typography.body, color: palette.textMuted },
  price: { ...typography.h2, color: palette.primary },
  perDay: { ...typography.body, color: palette.textMuted },
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.sm,
  },
  row: { flexDirection: 'row', justifyContent: 'space-between' },
  rowLabel: { ...typography.body, color: palette.textMuted },
  rowValue: { ...typography.bodyBold, color: palette.text, flexShrink: 1, textAlign: 'right' },
  section: { gap: spacing.xs },
  sectionTitle: { ...typography.h3, color: palette.text },
  description: { ...typography.body, color: palette.textMuted, lineHeight: 22 },
  ownerName: { ...typography.bodyBold, color: palette.text },
  ownerPhone: { ...typography.body, color: palette.primary },
  footer: {
    padding: spacing.lg,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.surface,
    gap: spacing.sm,
  },
  footerHint: { ...typography.caption, color: palette.warning, textAlign: 'center' },
});
