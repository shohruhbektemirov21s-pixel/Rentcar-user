import { ActivityIndicator, FlatList, StyleSheet, Text, View } from 'react-native';

import type { Booking, Payout } from '@/api/types';
import { Badge } from '@/components/Badge';
import { EmptyState, ErrorView, Loading } from '@/components/StateViews';
import { useBookings } from '@/features/bookings/queries';
import { usePayouts } from '@/features/payouts/queries';
import { formatDate, formatSom } from '@/lib/format';
import { t } from '@/lib/i18n';
import { payoutStatusMeta } from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';

/**
 * Owner payoutlari ro'yxati (M7.3). Payout DTO'da booking faqat ID —
 * mashina/sana ma'lumotini bookinglar keshining BARCHA yuklangan
 * sahifalaridan bog'lab ko'rsatamiz; topilmasa ID fallback qoladi.
 */
export function PayoutsScreen() {
  const payoutsQuery = usePayouts();
  const bookingsQuery = useBookings();

  if (payoutsQuery.isLoading) return <Loading />;
  if (payoutsQuery.isError || !payoutsQuery.data) {
    return <ErrorView error={payoutsQuery.error} onRetry={() => payoutsQuery.refetch()} />;
  }

  const payouts = payoutsQuery.data.pages.flatMap((page) => page.results);
  const bookingById = new Map<string, Booking>(
    (bookingsQuery.data?.pages ?? [])
      .flatMap((page) => page.results)
      .map((b): [string, Booking] => [b.id, b]),
  );

  const loadMore = () => {
    if (payoutsQuery.hasNextPage && !payoutsQuery.isFetchingNextPage) {
      payoutsQuery.fetchNextPage();
    }
  };

  return (
    <FlatList
      style={styles.container}
      contentContainerStyle={payouts.length ? styles.list : styles.emptyList}
      data={payouts}
      keyExtractor={(item) => item.id}
      renderItem={({ item }) => (
        <PayoutCard payout={item} booking={bookingById.get(item.booking)} />
      )}
      onEndReached={loadMore}
      onEndReachedThreshold={0.4}
      ListFooterComponent={
        payoutsQuery.isFetchingNextPage ? (
          <ActivityIndicator color={palette.primary} style={styles.footerSpinner} />
        ) : null
      }
      ListEmptyComponent={
        <EmptyState title={t.payouts.empty} hint={t.payouts.emptyHint} />
      }
    />
  );
}

function PayoutCard({ payout, booking }: { payout: Payout; booking?: Booking }) {
  const meta = payoutStatusMeta[payout.status];
  const title = booking
    ? `${booking.car.brand} ${booking.car.model}`
    : t.payouts.bookingFallback(payout.booking.slice(0, 8));

  return (
    <View style={styles.card}>
      <View style={styles.headerRow}>
        <Text style={styles.title} numberOfLines={1}>
          {title}
        </Text>
        <Badge label={meta.label} tone={meta.tone} />
      </View>
      {booking ? (
        <Text style={styles.dates}>
          {formatDate(booking.start_date)} – {formatDate(booking.end_date)}
        </Text>
      ) : null}
      <View style={styles.divider} />
      <Row label={t.payouts.gross} value={formatSom(payout.gross_amount)} />
      <Row label={t.payouts.commission} value={`− ${formatSom(payout.commission_amount)}`} />
      <View style={styles.row}>
        <Text style={styles.rowLabel}>{t.payouts.net}</Text>
        <Text style={styles.net}>{formatSom(payout.net_amount)}</Text>
      </View>
      {payout.paid_at ? (
        <Text style={styles.paidAt}>
          {t.payouts.statusPaid}: {formatDate(payout.paid_at)}
        </Text>
      ) : null}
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
  list: { padding: spacing.lg, gap: spacing.md },
  emptyList: { flexGrow: 1 },
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.xs,
  },
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: spacing.sm,
  },
  title: { ...typography.h3, color: palette.text, flexShrink: 1 },
  dates: { ...typography.caption, color: palette.textMuted },
  divider: { height: 1, backgroundColor: palette.border, marginVertical: spacing.xs },
  row: { flexDirection: 'row', justifyContent: 'space-between' },
  rowLabel: { ...typography.body, color: palette.textMuted },
  rowValue: { ...typography.bodyBold, color: palette.text },
  net: { ...typography.h3, color: palette.success },
  paidAt: { ...typography.caption, color: palette.textFaint },
  footerSpinner: { marginVertical: spacing.md },
});
