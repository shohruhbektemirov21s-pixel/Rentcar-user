import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import type { Booking } from '@/api/types';
import { Badge } from '@/components/Badge';
import { EmptyState, ErrorView, Loading } from '@/components/StateViews';
import { useBookings } from '@/features/bookings/queries';
import { formatDate, formatSom } from '@/lib/format';
import { t } from '@/lib/i18n';
import { bookingStatusMeta } from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { MainTabScreenProps } from '@/navigation/types';

export function BookingsScreen({ navigation }: MainTabScreenProps<'Bookings'>) {
  const query = useBookings();
  // Barcha yuklangan sahifalar bitta ro'yxatda.
  const bookings = query.data?.pages.flatMap((page) => page.results) ?? [];

  if (query.isLoading) return <Loading />;
  if (query.isError) return <ErrorView error={query.error} onRetry={() => query.refetch()} />;

  const loadMore = () => {
    if (query.hasNextPage && !query.isFetchingNextPage) query.fetchNextPage();
  };

  const renderItem = ({ item }: { item: Booking }) => {
    const meta = bookingStatusMeta[item.status];
    return (
      <Pressable
        onPress={() => navigation.navigate('BookingDetail', { bookingId: item.id })}
        style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      >
        <View style={styles.cardHeader}>
          <Text style={styles.carName}>
            {item.car.brand} {item.car.model}
          </Text>
          <Badge label={meta.label} tone={meta.tone} />
        </View>
        <Text style={styles.dates}>
          {formatDate(item.start_date)} — {formatDate(item.end_date)} · {item.days} {t.common.days}
        </Text>
        <Text style={styles.total}>{formatSom(item.total_price)}</Text>
      </Pressable>
    );
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>{t.booking.myBookings}</Text>
      <FlatList
        data={bookings}
        keyExtractor={(b) => b.id}
        renderItem={renderItem}
        contentContainerStyle={styles.list}
        showsVerticalScrollIndicator={false}
        ListEmptyComponent={<EmptyState title={t.booking.empty} />}
        onEndReached={loadMore}
        onEndReachedThreshold={0.4}
        ListFooterComponent={
          query.isFetchingNextPage ? (
            <ActivityIndicator color={palette.primary} style={styles.footerSpinner} />
          ) : null
        }
        refreshControl={
          <RefreshControl
            refreshing={query.isRefetching && !query.isFetchingNextPage}
            onRefresh={() => query.refetch()}
            tintColor={palette.primary}
          />
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  title: {
    ...typography.h2,
    color: palette.text,
    paddingTop: spacing.xxl + spacing.md,
    paddingHorizontal: spacing.lg,
  },
  list: { padding: spacing.lg, gap: spacing.md, flexGrow: 1 },
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.xs,
  },
  pressed: { opacity: 0.9 },
  cardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  carName: { ...typography.h3, color: palette.text, flex: 1, marginRight: spacing.sm },
  dates: { ...typography.caption, color: palette.textMuted },
  total: { ...typography.bodyBold, color: palette.primary },
  footerSpinner: { marginVertical: spacing.md },
});
