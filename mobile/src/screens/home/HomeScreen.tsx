import { useMemo, useState } from 'react';
import {
  FlatList,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import type { Car, SearchCarsParams } from '@/api/types';
import { CarCard } from '@/components/CarCard';
import { EmptyState, ErrorView, Loading } from '@/components/StateViews';
import { useCars } from '@/features/cars/queries';
import { DEFAULT_SEARCH_RADIUS_KM } from '@/lib/config';
import { useDebounced } from '@/lib/useDebounced';
import { t } from '@/lib/i18n';
import { palette, radius, spacing, typography } from '@/lib/theme';
import { useLocation } from '@/lib/useLocation';
import type { MainTabScreenProps } from '@/navigation/types';

export function HomeScreen({ navigation }: MainTabScreenProps<'Home'>) {
  const { coords, status: locStatus } = useLocation();
  const [search, setSearch] = useState('');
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

  // Joylashuv hali aniqlanmagan bo'lsa kutamiz (aks holda ikki marta so'rov).
  const waitingForLocation = locStatus === 'idle' || locStatus === 'loading';
  const query = useCars(params);

  const cars = query.data?.results ?? [];

  const renderItem = ({ item }: { item: Car }) => (
    <CarCard car={item} onPress={() => navigation.navigate('CarDetail', { carId: item.id })} />
  );

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>{t.home.title}</Text>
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
      ) : (
        <FlatList
          data={cars}
          keyExtractor={(c) => c.id}
          renderItem={renderItem}
          contentContainerStyle={styles.list}
          showsVerticalScrollIndicator={false}
          ListEmptyComponent={<EmptyState title={t.home.empty} />}
          refreshControl={
            <RefreshControl
              refreshing={query.isRefetching}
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
  title: { ...typography.h2, color: palette.text },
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
});
