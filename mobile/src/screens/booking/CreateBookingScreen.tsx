import { useMemo, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { Button } from '@/components/Button';
import { ErrorView, Loading } from '@/components/StateViews';
import { Stepper } from '@/components/Stepper';
import { useCreateBooking } from '@/features/bookings/queries';
import { useCar } from '@/features/cars/queries';
import { toApiError } from '@/api';
import { addDays, formatHuman, startOfToday, toISODate } from '@/lib/dates';
import { formatSom } from '@/lib/format';
import { t } from '@/lib/i18n';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';

export function CreateBookingScreen({ route, navigation }: RootStackScreenProps<'CreateBooking'>) {
  const { carId } = route.params;
  const carQuery = useCar(carId);

  const [startOffset, setStartOffset] = useState(0); // bugundan necha kun keyin
  const [days, setDays] = useState(1); // ijara davomiyligi (kun)
  const [error, setError] = useState<string | null>(null);

  const createBooking = useCreateBooking();

  const { startDate, endDate } = useMemo(() => {
    const start = addDays(startOfToday(), startOffset);
    // days=1 → shu kunning o'zi (backend ikkala kunni ham hisoblaydi).
    const end = addDays(start, days - 1);
    return { startDate: start, endDate: end };
  }, [startOffset, days]);

  if (carQuery.isLoading) return <Loading />;
  if (carQuery.isError || !carQuery.data) {
    return <ErrorView error={carQuery.error} onRetry={() => carQuery.refetch()} />;
  }

  const car = carQuery.data;
  const pricePerDay = Number(car.price_per_day);
  const total = Number.isNaN(pricePerDay) ? null : pricePerDay * days;

  const onSubmit = () => {
    setError(null);
    createBooking.mutate(
      { car: carId, start_date: toISODate(startDate), end_date: toISODate(endDate) },
      {
        onSuccess: (booking) => {
          navigation.replace('BookingDetail', { bookingId: booking.id });
        },
        onError: (err) => setError(toApiError(err).message),
      },
    );
  };

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scroll} showsVerticalScrollIndicator={false}>
        <View style={styles.card}>
          <Text style={styles.carTitle}>
            {car.brand} {car.model}
          </Text>
          <Text style={styles.carPrice}>
            {formatSom(car.price_per_day)}
            {t.common.perDay}
          </Text>
        </View>

        <Stepper
          label={t.booking.startDate}
          value={formatHuman(startDate)}
          onDecrement={() => setStartOffset((v) => Math.max(0, v - 1))}
          onIncrement={() => setStartOffset((v) => v + 1)}
          canDecrement={startOffset > 0}
        />

        <Stepper
          label={`${t.booking.endDate} (${days} ${t.common.days})`}
          value={formatHuman(endDate)}
          onDecrement={() => setDays((v) => Math.max(1, v - 1))}
          onIncrement={() => setDays((v) => v + 1)}
          canDecrement={days > 1}
        />

        <View style={styles.summary}>
          <SummaryRow label={`${formatSom(car.price_per_day)} × ${days}`} value={formatSom(total)} />
          <View style={styles.divider} />
          <SummaryRow label={t.booking.total} value={formatSom(total)} strong />
          <SummaryRow
            label={t.booking.depositHold}
            value={formatSom(car.effective_deposit)}
            muted
          />
        </View>

        {error ? <Text style={styles.error}>{error}</Text> : null}
      </ScrollView>

      <View style={styles.footer}>
        <Button
          title={t.booking.submit}
          onPress={onSubmit}
          loading={createBooking.isPending}
        />
      </View>
    </View>
  );
}

function SummaryRow({
  label,
  value,
  strong,
  muted,
}: {
  label: string;
  value: string;
  strong?: boolean;
  muted?: boolean;
}) {
  return (
    <View style={styles.summaryRow}>
      <Text style={[styles.summaryLabel, muted && styles.mutedText]}>{label}</Text>
      <Text style={[styles.summaryValue, strong && styles.strongValue, muted && styles.mutedText]}>
        {value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  scroll: { padding: spacing.lg, gap: spacing.md },
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
  },
  carTitle: { ...typography.h3, color: palette.text },
  carPrice: { ...typography.body, color: palette.primary, marginTop: spacing.xs },
  summary: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.sm,
  },
  summaryRow: { flexDirection: 'row', justifyContent: 'space-between' },
  summaryLabel: { ...typography.body, color: palette.text },
  summaryValue: { ...typography.bodyBold, color: palette.text },
  strongValue: { ...typography.h3, color: palette.primary },
  mutedText: { color: palette.textMuted },
  divider: { height: 1, backgroundColor: palette.border },
  error: { ...typography.caption, color: palette.danger, textAlign: 'center' },
  footer: {
    padding: spacing.lg,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.surface,
  },
});
