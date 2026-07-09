import { Image } from 'expo-image';
import { FlatList, Pressable, RefreshControl, StyleSheet, Text, View } from 'react-native';

import type { Car } from '@/api/types';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { EmptyState, ErrorView, Loading } from '@/components/StateViews';
import { useMyCars } from '@/features/cars/queries';
import { formatSom } from '@/lib/format';
import { t } from '@/lib/i18n';
import { carStatusMeta } from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';

const PLACEHOLDER = 'https://placehold.co/200x200/141C2B/64748B?text=🚗';

export function MyCarsScreen({ navigation }: RootStackScreenProps<'MyCars'>) {
  const query = useMyCars();
  const cars = query.data?.results ?? [];

  const renderItem = ({ item }: { item: Car }) => {
    const meta = carStatusMeta[item.status];
    return (
      <Pressable
        onPress={() => navigation.navigate('CarForm', { carId: item.id })}
        style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      >
        <Image
          source={item.photos[0]?.image ?? PLACEHOLDER}
          style={styles.thumb}
          contentFit="cover"
        />
        <View style={styles.info}>
          <Text style={styles.name} numberOfLines={1}>
            {item.brand} {item.model}
          </Text>
          <Text style={styles.price}>
            {formatSom(item.price_per_day)}
            {t.common.perDay}
          </Text>
          <Badge label={meta.label} tone={meta.tone} />
        </View>
      </Pressable>
    );
  };

  return (
    <View style={styles.container}>
      {query.isLoading ? (
        <Loading />
      ) : query.isError ? (
        <ErrorView error={query.error} onRetry={() => query.refetch()} />
      ) : (
        <FlatList
          data={cars}
          keyExtractor={(c) => c.id}
          renderItem={renderItem}
          contentContainerStyle={styles.list}
          showsVerticalScrollIndicator={false}
          ListEmptyComponent={
            <EmptyState title={t.owner.empty} hint={t.owner.emptyHint} />
          }
          refreshControl={
            <RefreshControl
              refreshing={query.isRefetching}
              onRefresh={() => query.refetch()}
              tintColor={palette.primary}
            />
          }
        />
      )}

      <View style={styles.footer}>
        <Button title={t.owner.addCar} onPress={() => navigation.navigate('CarForm', {})} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  list: { padding: spacing.lg, gap: spacing.md, flexGrow: 1 },
  card: {
    flexDirection: 'row',
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.sm,
    gap: spacing.md,
    alignItems: 'center',
  },
  pressed: { opacity: 0.9 },
  thumb: { width: 72, height: 72, borderRadius: radius.md, backgroundColor: palette.surfaceAlt },
  info: { flex: 1, gap: spacing.xs },
  name: { ...typography.h3, color: palette.text },
  price: { ...typography.body, color: palette.primary },
  footer: {
    padding: spacing.lg,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.surface,
  },
});
