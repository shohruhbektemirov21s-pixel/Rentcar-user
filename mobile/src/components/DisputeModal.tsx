import { useState } from 'react';
import { Modal, StyleSheet, Text, View } from 'react-native';

import { t } from '@/lib/i18n';
import { palette, radius, spacing, typography } from '@/lib/theme';

import { Button } from './Button';
import { TextField } from './TextField';

interface DisputeModalProps {
  visible: boolean;
  submitting: boolean;
  onClose: () => void;
  onSubmit: (reason: string) => void;
}

/** Ijarachi zalog ushlanishiga e'tiroz sababi (dispute) kiritadi. */
export function DisputeModal({ visible, submitting, onClose, onSubmit }: DisputeModalProps) {
  const [reason, setReason] = useState('');
  const [error, setError] = useState<string | null>(null);

  const submit = () => {
    const value = reason.trim();
    if (!value) {
      setError(t.dispute.reasonRequired);
      return;
    }
    setError(null);
    onSubmit(value);
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <Text style={styles.title}>{t.dispute.open}</Text>
          <Text style={styles.hint}>{t.dispute.openHint}</Text>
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
  actions: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.md },
  action: { flex: 1 },
});
