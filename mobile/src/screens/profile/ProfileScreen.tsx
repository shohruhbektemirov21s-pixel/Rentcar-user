import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { authApi, toApiError } from '@/api';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { TextField } from '@/components/TextField';
import { formatPhone } from '@/lib/format';
import { t } from '@/lib/i18n';
import { queryKeys } from '@/lib/queryClient';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { MainTabScreenProps } from '@/navigation/types';
import { useAuthStore } from '@/store/authStore';

export function ProfileScreen({ navigation }: MainTabScreenProps<'Profile'>) {
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const signOut = useAuthStore((s) => s.signOut);
  const qc = useQueryClient();

  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = useMutation({
    mutationFn: () => authApi.updateMe({ full_name: fullName.trim() }),
    onSuccess: (updated) => {
      setUser(updated);
      qc.setQueryData(queryKeys.me, updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    },
    onError: (err) => setError(toApiError(err).message),
  });

  if (!user) return null;

  const roleLabel = t.roles[user.role] ?? user.role;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.title}>{t.profile.title}</Text>

      <View style={styles.card}>
        <Text style={styles.phone}>{formatPhone(user.phone)}</Text>
        <View style={styles.badgeRow}>
          <Badge label={roleLabel} tone="info" />
          {user.is_verified ? (
            <Badge label={t.profile.verified} tone="success" />
          ) : (
            <Badge label={t.profile.notVerified} tone="warning" />
          )}
        </View>
      </View>

      <TextField
        label={t.profile.fullName}
        value={fullName}
        onChangeText={(v) => {
          setFullName(v);
          if (error) setError(null);
        }}
        placeholder={t.profile.fullNamePlaceholder}
        error={error}
        hint={saved ? t.profile.saved : undefined}
      />
      <Button
        title={t.common.save}
        onPress={() => save.mutate()}
        loading={save.isPending}
        disabled={fullName.trim() === (user.full_name ?? '')}
      />

      <View style={styles.spacer} />

      <Button
        title={t.owner.myCars}
        variant="secondary"
        onPress={() => navigation.navigate('MyCars')}
      />
      {user.role === 'owner' ? (
        <Button
          title={t.payouts.title}
          variant="secondary"
          onPress={() => navigation.navigate('Payouts')}
        />
      ) : null}
      <Button
        title={t.profile.kyc}
        variant="secondary"
        onPress={() => navigation.navigate('Kyc')}
      />
      <Button title={t.profile.logout} variant="ghost" onPress={() => void signOut()} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  content: { padding: spacing.lg, paddingTop: spacing.xxl + spacing.md, gap: spacing.md },
  title: { ...typography.h2, color: palette.text },
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.sm,
  },
  phone: { ...typography.h3, color: palette.text },
  badgeRow: { flexDirection: 'row', gap: spacing.sm },
  spacer: { height: spacing.lg },
});
