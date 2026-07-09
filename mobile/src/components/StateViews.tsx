import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';

import { toApiError } from '@/api';
import { t } from '@/lib/i18n';
import { palette, spacing, typography } from '@/lib/theme';

import { Button } from './Button';

export function Loading({ label = t.common.loading }: { label?: string }) {
  return (
    <View style={styles.center}>
      <ActivityIndicator color={palette.primary} size="large" />
      <Text style={styles.muted}>{label}</Text>
    </View>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <View style={styles.center}>
      <Text style={styles.emptyTitle}>{title}</Text>
      {hint ? <Text style={styles.muted}>{hint}</Text> : null}
    </View>
  );
}

export function ErrorView({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const apiError = toApiError(error);
  return (
    <View style={styles.center}>
      <Text style={styles.errorTitle}>{t.common.error}</Text>
      <Text style={styles.muted}>{apiError.message}</Text>
      {onRetry ? (
        <Button title={t.common.retry} variant="secondary" onPress={onRetry} style={styles.retry} />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.xl,
    gap: spacing.sm,
  },
  muted: { ...typography.body, color: palette.textMuted, textAlign: 'center' },
  emptyTitle: { ...typography.h3, color: palette.text, textAlign: 'center' },
  errorTitle: { ...typography.h3, color: palette.danger },
  retry: { marginTop: spacing.md, minWidth: 160 },
});
