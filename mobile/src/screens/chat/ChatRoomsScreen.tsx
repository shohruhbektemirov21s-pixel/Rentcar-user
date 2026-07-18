import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import type { ChatRoom } from '@/api/types';
import { EmptyState, ErrorView, Loading } from '@/components/StateViews';
import { useChatRooms } from '@/features/chat/queries';
import { t } from '@/lib/i18n';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { MainTabScreenProps } from '@/navigation/types';

export function ChatRoomsScreen({ navigation }: MainTabScreenProps<'Chat'>) {
  const query = useChatRooms();
  // Barcha yuklangan sahifalarni bitta ro'yxatga yig'amiz.
  const rooms = query.data?.pages.flatMap((page) => page.results) ?? [];

  if (query.isLoading) return <Loading />;
  if (query.isError) return <ErrorView error={query.error} onRetry={() => query.refetch()} />;

  // Ro'yxat oxiriga yetganda keyingi sahifani yuklaymiz.
  const loadMore = () => {
    if (query.hasNextPage && !query.isFetchingNextPage) void query.fetchNextPage();
  };

  const renderItem = ({ item }: { item: ChatRoom }) => {
    const title = `${item.car.brand} ${item.car.model}`;
    const preview = item.last_message?.text || item.peer.full_name || item.car.plate_number;
    return (
      <Pressable
        onPress={() =>
          navigation.navigate('ChatRoom', { roomId: item.id, title: item.peer.full_name || title })
        }
        style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      >
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>
            {(item.peer.full_name || title).charAt(0).toUpperCase()}
          </Text>
        </View>
        <View style={styles.body}>
          <View style={styles.rowTop}>
            <Text style={styles.name} numberOfLines={1}>
              {item.peer.full_name || title}
            </Text>
            {item.unread_count > 0 ? (
              <View style={styles.badge}>
                <Text style={styles.badgeText}>{item.unread_count}</Text>
              </View>
            ) : null}
          </View>
          <Text style={styles.preview} numberOfLines={1}>
            {preview}
          </Text>
        </View>
      </Pressable>
    );
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>{t.chat.title}</Text>
      <FlatList
        data={rooms}
        keyExtractor={(r) => r.id}
        renderItem={renderItem}
        contentContainerStyle={styles.list}
        showsVerticalScrollIndicator={false}
        ListEmptyComponent={<EmptyState title={t.chat.empty} hint={t.chat.emptyHint} />}
        onEndReached={loadMore}
        onEndReachedThreshold={0.4}
        ListFooterComponent={
          query.isFetchingNextPage ? (
            <ActivityIndicator color={palette.primary} style={styles.footerSpinner} />
          ) : null
        }
        refreshControl={
          <RefreshControl
            refreshing={query.isRefetching}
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
  list: { padding: spacing.lg, gap: spacing.sm, flexGrow: 1 },
  footerSpinner: { paddingVertical: spacing.md },
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
  },
  pressed: { opacity: 0.9 },
  avatar: {
    width: 44,
    height: 44,
    borderRadius: radius.pill,
    backgroundColor: palette.surfaceAlt,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: { ...typography.h3, color: palette.primary },
  body: { flex: 1, gap: spacing.xs },
  rowTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  name: { ...typography.bodyBold, color: palette.text, flex: 1, marginRight: spacing.sm },
  preview: { ...typography.caption, color: palette.textMuted },
  badge: {
    minWidth: 22,
    height: 22,
    borderRadius: radius.pill,
    paddingHorizontal: 6,
    backgroundColor: palette.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  badgeText: { ...typography.tiny, color: palette.onPrimary },
});
