import { useState } from 'react';
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';

import type { CreateIncidentPayload } from '@/api/types';
import { t } from '@/lib/i18n';
import { palette, radius, spacing, typography } from '@/lib/theme';

import { Button } from './Button';
import { TextField } from './TextField';

interface IncidentModalProps {
  visible: boolean;
  submitting: boolean;
  onClose: () => void;
  onSubmit: (payload: CreateIncidentPayload) => void;
}

/** Zarar (damage) yoki jarima (fine) kiritish — zalogdan ushlab qolish uchun. */
export function IncidentModal({ visible, submitting, onClose, onSubmit }: IncidentModalProps) {
  const [type, setType] = useState<'damage' | 'fine'>('damage');
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState<string | null>(null);

  const submit = () => {
    const value = amount.replace(/\s/g, '');
    if (!value || Number(value) <= 0) {
      setError('Summani kiriting');
      return;
    }
    setError(null);
    onSubmit({ type, amount: value, description: description.trim() });
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <Text style={styles.title}>{t.booking.addIncident}</Text>

          <View style={styles.typeRow}>
            <TypeChip label="Zarar" active={type === 'damage'} onPress={() => setType('damage')} />
            <TypeChip label="Jarima" active={type === 'fine'} onPress={() => setType('fine')} />
          </View>

          <TextField
            label={`Summa (${t.common.somm})`}
            value={amount}
            onChangeText={(v) => setAmount(v.replace(/[^\d]/g, ''))}
            keyboardType="number-pad"
            placeholder="0"
            error={error}
          />
          <TextField
            label={t.car.description}
            value={description}
            onChangeText={setDescription}
            placeholder="Izoh (ixtiyoriy)"
            multiline
          />

          <View style={styles.actions}>
            <Button title={t.common.cancel} variant="secondary" onPress={onClose} style={styles.action} />
            <Button title={t.common.save} onPress={submit} loading={submitting} style={styles.action} />
          </View>
        </View>
      </View>
    </Modal>
  );
}

function TypeChip({ label, active, onPress }: { label: string; active: boolean; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={[styles.chip, active && styles.chipActive]}>
      <Text style={[styles.chipText, active && styles.chipTextActive]}>{label}</Text>
    </Pressable>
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
  title: { ...typography.h2, color: palette.text, marginBottom: spacing.sm },
  typeRow: { flexDirection: 'row', gap: spacing.sm, marginBottom: spacing.md },
  chip: {
    flex: 1,
    height: 44,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: palette.surfaceAlt,
  },
  chipActive: { borderColor: palette.primary, backgroundColor: `${palette.primary}22` },
  chipText: { ...typography.bodyBold, color: palette.textMuted },
  chipTextActive: { color: palette.primary },
  actions: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.md },
  action: { flex: 1 },
});
