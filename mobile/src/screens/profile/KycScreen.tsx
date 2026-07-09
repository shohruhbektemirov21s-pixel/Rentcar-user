import { type ReactNode } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { toApiError } from '@/api';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { ErrorView, Loading } from '@/components/StateViews';
import { useKycStatus, useStartMyId } from '@/features/kyc/queries';
import { t } from '@/lib/i18n';
import { palette, radius, spacing, typography } from '@/lib/theme';

export function KycScreen() {
  const query = useKycStatus();
  const startMyId = useStartMyId();

  if (query.isLoading) return <Loading />;
  if (query.isError || !query.data) {
    return <ErrorView error={query.error} onRetry={() => query.refetch()} />;
  }

  const profile = query.data;
  const verified = profile.myid_status === 'verified';

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.subtitle}>{t.kyc.subtitle}</Text>

      <View style={styles.card}>
        <Row
          label={t.kyc.statusLabel}
          badge={
            verified ? (
              <Badge label={t.profile.verified} tone="success" />
            ) : (
              <Badge label={profile.myid_status} tone="warning" />
            )
          }
        />
        <View style={styles.divider} />
        <Row
          label={t.kyc.passport}
          value={profile.passport_no || '—'}
        />
        <Row
          label={t.kyc.license}
          badge={
            profile.license_verified ? (
              <Badge label={t.kyc.licenseOk} tone="success" />
            ) : (
              <Badge label={t.kyc.licenseNo} tone="danger" />
            )
          }
        />
        {profile.license_no ? <Row label={t.kyc.license} value={profile.license_no} /> : null}
      </View>

      {startMyId.isError ? <ErrorView error={startMyId.error} /> : null}

      {!verified ? (
        <Button
          title={t.kyc.startBtn}
          onPress={() => startMyId.mutate()}
          loading={startMyId.isPending}
        />
      ) : null}

      {startMyId.isError ? (
        <Text style={styles.error}>{toApiError(startMyId.error).message}</Text>
      ) : null}
    </ScrollView>
  );
}

function Row({
  label,
  value,
  badge,
}: {
  label: string;
  value?: string;
  badge?: ReactNode;
}) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      {badge ?? <Text style={styles.rowValue}>{value}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  content: { padding: spacing.lg, gap: spacing.md },
  subtitle: { ...typography.body, color: palette.textMuted },
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.sm,
  },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  rowLabel: { ...typography.body, color: palette.textMuted },
  rowValue: { ...typography.bodyBold, color: palette.text },
  divider: { height: 1, backgroundColor: palette.border },
  error: { ...typography.caption, color: palette.danger, textAlign: 'center' },
});
