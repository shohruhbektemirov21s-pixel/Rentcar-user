import { useState } from 'react';
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';

import { t } from '@/lib/i18n';
import { MAX_RATING } from '@/lib/rating';
import { palette, radius, spacing, typography } from '@/lib/theme';

import { Button } from './Button';
import { TextField } from './TextField';

interface ReviewModalProps {
  visible: boolean;
  submitting: boolean;
  onClose: () => void;
  onSubmit: (rating: number, text: string) => void;
}

const STARS = Array.from({ length: MAX_RATING }, (_, i) => i + 1);

/** Yakunlangan ijaraga 1–5 yulduz + ixtiyoriy izoh bilan baho berish (M7.1). */
export function ReviewModal({ visible, submitting, onClose, onSubmit }: ReviewModalProps) {
  const [rating, setRating] = useState(0);
  const [text, setText] = useState('');
  const [error, setError] = useState<string | null>(null);

  const submit = () => {
    if (rating < 1) {
      setError(t.review.ratingRequired);
      return;
    }
    setError(null);
    onSubmit(rating, text.trim());
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <Text style={styles.title}>{t.review.rate}</Text>
          <Text style={styles.hint}>{t.review.modalHint}</Text>

          <View style={styles.starRow}>
            {STARS.map((value) => (
              <Pressable
                key={value}
                accessibilityRole="button"
                accessibilityLabel={`${value}/${MAX_RATING}`}
                accessibilityState={{ selected: value <= rating }}
                onPress={() => {
                  setRating(value);
                  if (error) setError(null);
                }}
                hitSlop={4}
                style={styles.starBtn}
              >
                <Text style={[styles.star, value <= rating && styles.starActive]}>
                  {value <= rating ? '★' : '☆'}
                </Text>
              </Pressable>
            ))}
          </View>
          {error ? <Text style={styles.error}>{error}</Text> : null}

          <TextField
            label={t.review.commentLabel}
            value={text}
            onChangeText={setText}
            placeholder={t.review.commentPlaceholder}
            multiline
            style={styles.textarea}
          />

          <View style={styles.actions}>
            <Button
              title={t.common.cancel}
              variant="secondary"
              onPress={onClose}
              style={styles.action}
            />
            <Button
              title={t.review.submit}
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
  hint: { ...typography.caption, color: palette.textMuted },
  starRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    gap: spacing.sm,
    marginVertical: spacing.md,
  },
  starBtn: { padding: spacing.xs },
  star: { fontSize: 36, color: palette.textFaint },
  starActive: { color: palette.warning },
  error: { ...typography.caption, color: palette.danger, textAlign: 'center' },
  textarea: { height: 88, paddingTop: spacing.md, textAlignVertical: 'top' },
  actions: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.sm },
  action: { flex: 1 },
});
