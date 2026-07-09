import { StyleSheet, Text, View } from 'react-native';

import { palette, radius, spacing, typography } from '@/lib/theme';

type Tone = 'neutral' | 'success' | 'warning' | 'danger' | 'info';

const toneColor: Record<Tone, string> = {
  neutral: palette.textMuted,
  success: palette.success,
  warning: palette.warning,
  danger: palette.danger,
  info: palette.primary,
};

export function Badge({ label, tone = 'neutral' }: { label: string; tone?: Tone }) {
  const color = toneColor[tone];
  return (
    <View style={[styles.badge, { backgroundColor: `${color}22`, borderColor: `${color}55` }]}>
      <Text style={[styles.text, { color }]}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    alignSelf: 'flex-start',
    paddingHorizontal: spacing.sm,
    paddingVertical: 3,
    borderRadius: radius.pill,
    borderWidth: 1,
  },
  text: { ...typography.tiny },
});
