import { Pressable, StyleSheet, Text, View } from 'react-native';

import { palette, radius, spacing, typography } from '@/lib/theme';

interface StepperProps {
  label: string;
  value: string;
  onDecrement: () => void;
  onIncrement: () => void;
  canDecrement?: boolean;
  canIncrement?: boolean;
}

/** Sana / son tanlash uchun +/− bilan yengil boshqaruv (tashqi bog'liqliksiz). */
export function Stepper({
  label,
  value,
  onDecrement,
  onIncrement,
  canDecrement = true,
  canIncrement = true,
}: StepperProps) {
  return (
    <View style={styles.wrap}>
      <Text style={styles.label}>{label}</Text>
      <View style={styles.control}>
        <Btn text="−" onPress={onDecrement} disabled={!canDecrement} />
        <Text style={styles.value}>{value}</Text>
        <Btn text="+" onPress={onIncrement} disabled={!canIncrement} />
      </View>
    </View>
  );
}

function Btn({ text, onPress, disabled }: { text: string; onPress: () => void; disabled?: boolean }) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [styles.btn, pressed && styles.pressed, disabled && styles.disabled]}
    >
      <Text style={styles.btnText}>{text}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  wrap: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  label: { ...typography.body, color: palette.textMuted, flex: 1 },
  control: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  value: { ...typography.bodyBold, color: palette.text, minWidth: 96, textAlign: 'center' },
  btn: {
    width: 40,
    height: 40,
    borderRadius: radius.sm,
    backgroundColor: palette.surfaceAlt,
    alignItems: 'center',
    justifyContent: 'center',
  },
  btnText: { ...typography.h3, color: palette.text },
  pressed: { opacity: 0.7 },
  disabled: { opacity: 0.3 },
});
