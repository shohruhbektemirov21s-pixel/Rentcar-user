import { useMemo, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import MapView, { Marker } from 'react-native-maps';

import type { Car, SearchCarsParams } from '@/api/types';
import { CarCard } from '@/components/CarCard';
import { EmptyState, ErrorView, Loading } from '@/components/StateViews';
import { useCars } from '@/features/cars/queries';
import { DEFAULT_SEARCH_RADIUS_KM } from '@/lib/config';
import { formatSom } from '@/lib/format';
import { useDebounced } from '@/lib/useDebounced';
import { t } from '@/lib/i18n';
import { carsWithCoords, initialMapRegion } from '@/lib/mapRegion';
import { darkMapStyle } from '@/lib/mapStyle';
import { palette, radius, spacing, typography } from '@/lib/theme';
import { useLocation } from '@/lib/useLocation';
import type { MainTabScreenProps } from '@/navigation/types';

type ViewMode = 'list' | 'map';

export function HomeScreen({ navigation }: MainTabScreenProps<'Home'>) {
  const { coords, status: locStatus } = useLocation();
  const [search, setSearch] = useState('');
  const [viewMode, setViewMode] = useState<ViewMode>('list');
  const debouncedSearch = useDebounced(search, 350);

  const params: SearchCarsParams = useMemo(
    () => ({
      lat: coords?.lat,
      lng: coords?.lng,
      radius: DEFAULT_SEARCH_RADIUS_KM,
      brand: debouncedSearch.trim() || undefined,
    }),
    [coords, debouncedSearch],
  );

  // Joylashuv aniqlangunicha so'rovni o'chirib turamiz (enabled=false) —
  // aks holda avval koordinatasiz, keyin koordinatali ikki so'rov ketadi.
  const waitingForLocation = locStatus === 'idle' || locStatus === 'loading';
  const query = useCars(params, !waitingForLocation);

  // Barcha yuklangan sahifalarni bitta ro'yxatga yig'amiz.
  const cars = useMemo(
    () => query.data?.pages.flatMap((page) => page.results) ?? [],
    [query.data],
  );

  const loadMore = () => {
    if (query.hasNextPage && !query.isFetchingNextPage) query.fetchNextPage();
  };

  const renderItem = ({ item }: { item: Car }) => (
    <CarCard car={item} onPress={() => navigation.navigate('CarDetail', { carId: item.id })} />
  );

  const isMap = viewMode === 'map';

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <View style={styles.titleRow}>
          <Text style={styles.title}>{t.home.title}</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={isMap ? t.home.listView : t.home.mapView}
            onPress={() => setViewMode(isMap ? 'list' : 'map')}
            style={({ pressed }) => [styles.toggle, pressed && styles.togglePressed]}
          >
            <Text style={styles.toggleIcon}>{isMap ? '📃' : '🗺️'}</Text>
            <Text style={styles.toggleLabel}>{isMap ? t.home.listView : t.home.mapView}</Text>
          </Pressable>
        </View>
        <View style={styles.searchWrap}>
          <Text style={styles.searchIcon}>🔍</Text>
          <TextInput
            value={search}
            onChangeText={setSearch}
            placeholder={t.home.searchPlaceholder}
            placeholderTextColor={palette.textFaint}
            style={styles.searchInput}
            returnKeyType="search"
          />
        </View>
        {locStatus === 'denied' ? (
          <Text style={styles.notice}>{t.home.locationDenied}</Text>
        ) : null}
      </View>

      {waitingForLocation || (query.isLoading && cars.length === 0) ? (
        <Loading />
      ) : query.isError ? (
        <ErrorView error={query.error} onRetry={() => query.refetch()} />
      ) : isMap ? (
        // TODO(standalone): Android release build uchun app.json'ga
        // `android.config.googleMaps.apiKey` kiritilishi kerak (kontrakt §M7.7).
        // Expo Go'da kalit shart emas, shuning uchun hozircha qo'shilmagan.
        <MapView
          style={styles.map}
          initialRegion={initialMapRegion(coords)}
          customMapStyle={darkMapStyle}
        >
          {carsWithCoords(cars).map((car) => (
            <Marker
              key={car.id}
              coordinate={{ latitude: car.latitude, longitude: car.longitude }}
              onPress={() => navigation.navigate('CarDetail', { carId: car.id })}
              tracksViewChanges={false}
            >
              <View style={styles.priceBadge}>
                <Text style={styles.priceBadgeText}>{formatSom(car.price_per_day)}</Text>
              </View>
            </Marker>
          ))}
        </MapView>
      ) : (
        <FlatList
          data={cars}
          keyExtractor={(c) => c.id}
          renderItem={renderItem}
          contentContainerStyle={styles.list}
          showsVerticalScrollIndicator={false}
          ListEmptyComponent={<EmptyState title={t.home.empty} />}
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
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  header: { paddingTop: spacing.xxl + spacing.md, paddingHorizontal: spacing.lg, gap: spacing.md },
  titleRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  title: { ...typography.h2, color: palette.text, flexShrink: 1 },
  toggle: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    backgroundColor: palette.surface,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: palette.border,
    paddingVertical: spacing.xs,
    paddingHorizontal: spacing.md,
  },
  togglePressed: { opacity: 0.85 },
  toggleIcon: { fontSize: 15 },
  toggleLabel: { ...typography.caption, color: palette.text },
  map: { flex: 1, marginTop: spacing.md },
  priceBadge: {
    backgroundColor: palette.surface,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: palette.border,
    paddingVertical: spacing.xs,
    paddingHorizontal: spacing.sm,
  },
  priceBadgeText: { ...typography.tiny, color: palette.text },
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: palette.surface,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    paddingHorizontal: spacing.md,
  },
  searchIcon: { fontSize: 15, marginRight: spacing.sm },
  searchInput: { flex: 1, height: 48, color: palette.text, ...typography.body },
  notice: { ...typography.caption, color: palette.warning },
  list: { padding: spacing.lg, paddingBottom: spacing.xxl },
  footerSpinner: { marginVertical: spacing.md },
});
