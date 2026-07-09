import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import {
  FlatList,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import type { ChatMessage } from '@/api/types';
import { ErrorView, Loading } from '@/components/StateViews';
import {
  useChatMessages,
  useMarkRoomRead,
  useSendMessage,
} from '@/features/chat/queries';
import { useChatSocket } from '@/features/chat/useChatSocket';
import { t } from '@/lib/i18n';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';
import { useAuthStore } from '@/store/authStore';

/** Server (eng eski→yangi) va real-time xabarlarni ID bo'yicha birlashtiradi. */
function mergeMessages(base: ChatMessage[], incoming: ChatMessage[]): ChatMessage[] {
  const map = new Map<string, ChatMessage>();
  for (const m of base) map.set(m.id, m);
  for (const m of incoming) map.set(m.id, m);
  return Array.from(map.values()).sort((a, b) => a.created_at.localeCompare(b.created_at));
}

export function ChatScreen({ route, navigation }: RootStackScreenProps<'ChatRoom'>) {
  const { roomId, title } = route.params;
  const currentUserId = useAuthStore((s) => s.user?.id);

  const query = useChatMessages(roomId);
  const restSend = useSendMessage(roomId);
  const markRead = useMarkRoomRead(roomId);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState('');
  const listRef = useRef<FlatList<ChatMessage>>(null);

  useLayoutEffect(() => {
    if (title) navigation.setOptions({ title });
  }, [navigation, title]);

  // Server javobi kelganda mahalliy real-time xabarlar bilan birlashtiramiz.
  useEffect(() => {
    if (!query.data) return;
    setMessages((prev) => mergeMessages(query.data.results, prev));
  }, [query.data]);

  const appendMessage = useCallback(
    (message: ChatMessage) => {
      setMessages((prev) => mergeMessages(prev, [message]));
      if (message.sender !== currentUserId) markRead.mutate();
    },
    [currentUserId, markRead],
  );

  const socket = useChatSocket({ roomId, onMessage: appendMessage });

  // Ochilganda o'qilmaganlarni belgilaymiz.
  useEffect(() => {
    markRead.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roomId]);

  useEffect(() => {
    if (messages.length) listRef.current?.scrollToEnd({ animated: true });
  }, [messages.length]);

  const onSend = () => {
    const text = draft.trim();
    if (!text) return;
    setDraft('');
    const sentOverSocket = socket.sendMessage(text);
    if (!sentOverSocket) {
      // WebSocket ochiq emas — REST orqali yuboramiz va javobni ro'yxatga qo'shamiz.
      restSend.mutate(text, { onSuccess: (message) => appendMessage(message) });
    }
  };

  if (query.isLoading) return <Loading />;
  if (query.isError) {
    return <ErrorView error={query.error} onRetry={() => query.refetch()} />;
  }

  const renderItem = ({ item }: { item: ChatMessage }) => {
    const mine = item.sender === currentUserId;
    return (
      <View style={[styles.bubbleRow, mine ? styles.rowMine : styles.rowTheirs]}>
        <View style={[styles.bubble, mine ? styles.bubbleMine : styles.bubbleTheirs]}>
          {item.text ? (
            <Text style={[styles.text, mine && styles.textMine]}>{item.text}</Text>
          ) : null}
        </View>
      </View>
    );
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      keyboardVerticalOffset={90}
    >
      {socket.status !== 'open' ? (
        <Text style={styles.banner}>
          {socket.status === 'connecting' ? t.chat.connecting : t.chat.offline}
        </Text>
      ) : null}
      <FlatList
        ref={listRef}
        data={messages}
        keyExtractor={(m) => m.id}
        renderItem={renderItem}
        contentContainerStyle={styles.list}
        showsVerticalScrollIndicator={false}
        ListEmptyComponent={<Text style={styles.empty}>{t.chat.messagesEmpty}</Text>}
        onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: false })}
      />
      <View style={styles.inputBar}>
        <TextInput
          style={styles.input}
          value={draft}
          onChangeText={setDraft}
          placeholder={t.chat.inputPlaceholder}
          placeholderTextColor={palette.textFaint}
          multiline
        />
        <Pressable
          onPress={onSend}
          disabled={!draft.trim()}
          style={({ pressed }) => [
            styles.sendBtn,
            !draft.trim() && styles.sendDisabled,
            pressed && styles.pressed,
          ]}
        >
          <Text style={styles.sendText}>{t.chat.send}</Text>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  banner: {
    ...typography.tiny,
    color: palette.warning,
    textAlign: 'center',
    paddingVertical: spacing.xs,
    backgroundColor: palette.surface,
  },
  list: { padding: spacing.lg, gap: spacing.xs, flexGrow: 1 },
  empty: {
    ...typography.body,
    color: palette.textMuted,
    textAlign: 'center',
    marginTop: spacing.xxl,
  },
  bubbleRow: { flexDirection: 'row' },
  rowMine: { justifyContent: 'flex-end' },
  rowTheirs: { justifyContent: 'flex-start' },
  bubble: {
    maxWidth: '80%',
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderRadius: radius.lg,
  },
  bubbleMine: { backgroundColor: palette.primary, borderTopRightRadius: radius.sm },
  bubbleTheirs: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderTopLeftRadius: radius.sm,
  },
  text: { ...typography.body, color: palette.text },
  textMine: { color: palette.onPrimary },
  inputBar: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: spacing.sm,
    padding: spacing.md,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.surface,
  },
  input: {
    flex: 1,
    maxHeight: 120,
    minHeight: 44,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    backgroundColor: palette.bg,
    color: palette.text,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    ...typography.body,
  },
  sendBtn: {
    height: 44,
    paddingHorizontal: spacing.lg,
    borderRadius: radius.md,
    backgroundColor: palette.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sendDisabled: { opacity: 0.5 },
  pressed: { opacity: 0.85 },
  sendText: { ...typography.bodyBold, color: palette.onPrimary },
});
