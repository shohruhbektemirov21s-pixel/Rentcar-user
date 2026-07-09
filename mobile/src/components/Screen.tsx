import { type ReactNode } from 'react';
import { StyleSheet, View, type ViewStyle } from 'react-native';
import { SafeAreaView, type Edge } from 'react-native-safe-area-context';

import { palette, spacing } from '@/lib/theme';

interface ScreenProps {
  children: ReactNode;
  padded?: boolean;
  edges?: Edge[];
  style?: ViewStyle;
}

/** Barcha ekranlar uchun yagona xavfsiz-zona + fon konteyneri. */
export function Screen({ children, padded = true, edges = ['top', 'bottom'], style }: ScreenProps) {
  return (
    <SafeAreaView style={styles.safe} edges={edges}>
      <View style={[styles.inner, padded && styles.padded, style]}>{children}</View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: palette.bg },
  inner: { flex: 1 },
  padded: { paddingHorizontal: spacing.lg },
});
