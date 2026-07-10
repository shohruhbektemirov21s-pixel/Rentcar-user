import { useState } from 'react';
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';

import type { DisputeType } from '@/api/types';
import { t } from '@/lib/i18n';
import { disputeTypeLabels, disputeTypes } from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';

import { Button } from './Button';
import { TextField } from './TextField';

interface DisputeModalProps {
  visible: boolean;
  submitting: boolean;
  onClose: () => void;
  onSubmit: (reason: string, type: DisputeType) => void;
}

/** Ijarachi zalog ushlanishiga e'tiroz sababi va turini (M7.4) kiritadi. */
export function DisputeModal({ visible, submitting, onClose, onSubmit }: DisputeModalProps) {
  const [reason, setReason] = useState('');
  const [type, setType] = useState<DisputeType>('deposit');
  const [error, setError] = useState<string | null>(null);

  const submit = () => {
    const value = reason.trim();
    if (!value) {
      setError(t.dispute.reasonRequired);
      return;
    }
    setError(null);
    onSubmit(value, type);
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <Text style={styles.title}>{t.dispute.open}</Text>
          <Text style={styles.hint}>{t.dispute.openHint}</Text>

          <Text style={styles.typeLabel}>{t.dispute.typeLabel}</Text>
          <View style={styles.typeRow}>
            {disputeTypes.map((value) => (
              <Pressable
                key={value}
                accessibilityRole="button"
                accessibilityState={{ selected: type === value }}
                onPress={() => setType(value)}
                style={[styles.chip, type === value && styles.chipActive]}
              >
                <Text style={[styles.chipText, type === value && styles.chipTextActive]}>
                  {disputeTypeLabels[value]}
                </Text>
              </Pressable>
            ))}
          </View>

          <TextField
            label={t.dispute.reasonLabel}
            value={reason}
            onChangeText={setReason}
            placeholder={t.dispute.reasonPlaceholder}
            error={error}
            multiline
          />
          <View style={styles.actions}>
            <Button
              title={t.common.cancel}
              variant="secondary"
              onPress={onClose}
              style={styles.action}
            />
            <Button
              title={t.dispute.submit}
              onPress={submit}
              loading={submitting}
              style={styles.action}
            />
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: '#000A', justifyContent: 'flex-end' },
  sheet: {
    backgroundColor: palette.surface,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    padding: spacing.lg,
    paddingBottom: spacing.xxl,
    gap: spacing.sm,
  },
  title: { ...typography.h2, color: palette.text },
  hint: { ...typography.caption, color: palette.textMuted, marginBottom: spacing.sm },
  typeLabel: { ...typography.caption, color: palette.textMuted },
  typeRow: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, marginBottom: spacing.sm },
  chip: {
    paddingHorizontal: spacing.md,
    height: 40,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    backgroundColor: palette.surfaceAlt,
    justifyContent: 'center',
  },
  chipActive: { borderColor: palette.primary, backgroundColor: `${palette.primary}22` },
  chipText: { ...typography.bodyBold, color: palette.textMuted },
  chipTextActive: { color: palette.primary },
  actions: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.md },
  action: { flex: 1 },
});
