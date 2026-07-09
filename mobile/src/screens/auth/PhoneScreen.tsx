import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { KeyboardAvoidingView, Platform, StyleSheet, Text, View } from 'react-native';

import { authApi, toApiError } from '@/api';
import { Button } from '@/components/Button';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { formatPhone, isValidUzPhone, normalizePhone } from '@/lib/format';
import { t } from '@/lib/i18n';
import { palette, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';

export function PhoneScreen({ navigation }: RootStackScreenProps<'Phone'>) {
  const [raw, setRaw] = useState('+998 ');
  const [error, setError] = useState<string | null>(null);

  const phone = normalizePhone(raw);

  const mutation = useMutation({
    mutationFn: () => authApi.requestOtp(phone),
    onSuccess: (data) => {
      navigation.navigate('Otp', { phone, debugCode: data.debug_code });
    },
    onError: (err) => setError(toApiError(err).message),
  });

  const onSubmit = () => {
    setError(null);
    if (!isValidUzPhone(phone)) {
      setError(t.auth.invalidPhone);
      return;
    }
    mutation.mutate();
  };

  return (
    <Screen>
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <View style={styles.header}>
          <Text style={styles.logo}>🚗</Text>
          <Text style={styles.title}>{t.auth.phoneTitle}</Text>
          <Text style={styles.subtitle}>{t.auth.phoneSubtitle}</Text>
        </View>

        <TextField
          label={t.auth.phoneLabel}
          value={raw}
          onChangeText={(v) => {
            setRaw(v);
            if (error) setError(null);
          }}
          onBlur={() => setRaw(formatPhone(normalizePhone(raw)))}
          placeholder={t.auth.phonePlaceholder}
          keyboardType="phone-pad"
          autoFocus
          error={error}
          maxLength={20}
        />

        <Button
          title={t.auth.sendCode}
          onPress={onSubmit}
          loading={mutation.isPending}
          disabled={raw.replace(/\D/g, '').length < 12}
        />
      </KeyboardAvoidingView>
    </Screen>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1, justifyContent: 'center' },
  header: { alignItems: 'center', marginBottom: spacing.xxl },
  logo: { fontSize: 56, marginBottom: spacing.md },
  title: { ...typography.h1, color: palette.text, marginBottom: spacing.xs },
  subtitle: { ...typography.body, color: palette.textMuted, textAlign: 'center' },
});
