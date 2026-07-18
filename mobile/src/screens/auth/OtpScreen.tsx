import { useMutation } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  type TextInput,
} from 'react-native';

import { authApi, toApiError } from '@/api';
import { Button } from '@/components/Button';
import { Screen } from '@/components/Screen';
import { TextField } from '@/components/TextField';
import { OTP_LENGTH } from '@/lib/config';
import { formatPhone } from '@/lib/format';
import { t } from '@/lib/i18n';
import { palette, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';
import { useAuthStore } from '@/store/authStore';

const RESEND_SECONDS = 60;

export function OtpScreen({ route }: RootStackScreenProps<'Otp'>) {
  const { phone, debugCode } = route.params;
  const signIn = useAuthStore((s) => s.signIn);

  // DEBUG rejimida backend kodni qaytaradi — avtomatto'ldiramiz (dev qulaylik).
  const [code, setCode] = useState(debugCode ?? '');
  const [error, setError] = useState<string | null>(null);
  const [seconds, setSeconds] = useState(RESEND_SECONDS);
  const inputRef = useRef<TextInput>(null);

  useEffect(() => {
    if (seconds <= 0) return;
    const id = setInterval(() => setSeconds((s) => s - 1), 1000);
    return () => clearInterval(id);
  }, [seconds]);

  const verify = useMutation({
    mutationFn: () => authApi.verifyOtp(phone, code),
    onSuccess: async (auth) => {
      // signIn store'ni yangilaydi → RootNavigator ilova oqimiga o'tadi.
      // SecureStore'ga yozish xato bersa, foydalanuvchi jim qolib ketmasin —
      // xatoni odatdagi UI orqali ko'rsatamiz.
      try {
        await signIn(auth);
      } catch (err) {
        setError(toApiError(err).message);
      }
    },
    onError: (err) => setError(toApiError(err).message),
  });

  const resend = useMutation({
    mutationFn: () => authApi.requestOtp(phone),
    onSuccess: (data) => {
      setSeconds(RESEND_SECONDS);
      if (data.debug_code) setCode(data.debug_code);
    },
    onError: (err) => setError(toApiError(err).message),
  });

  const onVerify = () => {
    setError(null);
    if (code.length !== OTP_LENGTH) {
      setError(t.auth.invalidCode);
      return;
    }
    verify.mutate();
  };

  return (
    <Screen>
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <Text style={styles.title}>{t.auth.otpTitle}</Text>
        <Text style={styles.subtitle}>{t.auth.otpSubtitle(formatPhone(phone))}</Text>

        <TextField
          ref={inputRef}
          label={t.auth.otpLabel}
          value={code}
          onChangeText={(v) => {
            setCode(v.replace(/\D/g, '').slice(0, OTP_LENGTH));
            if (error) setError(null);
          }}
          placeholder="••••••"
          keyboardType="number-pad"
          autoFocus
          maxLength={OTP_LENGTH}
          error={error}
          style={styles.codeInput}
        />

        <Button
          title={t.auth.verify}
          onPress={onVerify}
          loading={verify.isPending}
          disabled={code.length !== OTP_LENGTH}
        />

        <Pressable
          onPress={() => resend.mutate()}
          disabled={seconds > 0 || resend.isPending}
          style={styles.resend}
        >
          <Text style={[styles.resendText, seconds > 0 && styles.resendDisabled]}>
            {seconds > 0 ? t.auth.resendIn(seconds) : t.auth.resend}
          </Text>
        </Pressable>
      </KeyboardAvoidingView>
    </Screen>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1, justifyContent: 'center' },
  title: { ...typography.h1, color: palette.text, marginBottom: spacing.xs },
  subtitle: { ...typography.body, color: palette.textMuted, marginBottom: spacing.xl },
  codeInput: { fontSize: 24, letterSpacing: 8, textAlign: 'center' },
  resend: { marginTop: spacing.lg, alignItems: 'center' },
  resendText: { ...typography.bodyBold, color: palette.primary },
  resendDisabled: { color: palette.textFaint },
});
