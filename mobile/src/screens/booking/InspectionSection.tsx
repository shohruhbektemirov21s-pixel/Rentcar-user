import { Image } from 'expo-image';
import * as ImagePicker from 'expo-image-picker';
import { useState } from 'react';
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';

import { toApiError } from '@/api';
import type { InspectionPhase, UploadFile } from '@/api/types';
import { Button } from '@/components/Button';
import { TextField } from '@/components/TextField';
import {
  useInspectionPhotos,
  useUploadInspectionPhoto,
} from '@/features/bookings/queries';
import { t } from '@/lib/i18n';
import {
  INSPECTION_SLOTS,
  isOdometerSlot,
  photoForSlot,
  slotLabel,
} from '@/lib/inspection';
import { palette, radius, spacing, typography } from '@/lib/theme';

interface InspectionSectionProps {
  bookingId: string;
  phase: InspectionPhase;
  onError: (message: string) => void;
}

/**
 * Topshirish (pre) / qaytarish (post) dalil-rasmlari: 6 slotli 2×3 grid (M7.2).
 * Bo'sh slot bosilsa galereyadan rasm tanlanadi; to'la slot qayta bosilsa
 * almashtiriladi. Odometr slotiga ixtiyoriy km ko'rsatkichi so'raladi.
 */
export function InspectionSection({ bookingId, phase, onError }: InspectionSectionProps) {
  const photosQuery = useInspectionPhotos(bookingId);
  const upload = useUploadInspectionPhoto(bookingId);

  const [uploadingSlot, setUploadingSlot] = useState<number | null>(null);
  // Odometr sloti: rasm tanlangach km so'raladigan kichik modal.
  const [pendingImage, setPendingImage] = useState<UploadFile | null>(null);
  const [pendingSlot, setPendingSlot] = useState<number | null>(null);
  const [odometer, setOdometer] = useState('');

  const doUpload = (slot: number, image: UploadFile, odometerKm?: number) => {
    setUploadingSlot(slot);
    upload.mutate(
      { phase, slot, image, odometer_km: odometerKm ?? null },
      {
        onError: (err) => onError(toApiError(err).message),
        onSettled: () => setUploadingSlot(null),
      },
    );
  };

  const pickForSlot = async (slot: number) => {
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) {
      onError(t.inspection.galleryDenied);
      return;
    }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
      quality: 0.7,
    });
    if (result.canceled || !result.assets[0]) return;
    const asset = result.assets[0];
    const image: UploadFile = {
      uri: asset.uri,
      name: asset.fileName ?? `inspection_${phase}_${slot}_${Date.now()}.jpg`,
      type: asset.mimeType ?? 'image/jpeg',
    };
    if (isOdometerSlot(slot)) {
      // Avval km ko'rsatkichini so'raymiz (ixtiyoriy), keyin yuklaymiz.
      setPendingImage(image);
      setPendingSlot(slot);
      setOdometer('');
      return;
    }
    doUpload(slot, image);
  };

  const closeOdometerModal = () => {
    setPendingImage(null);
    setPendingSlot(null);
  };

  const submitOdometer = () => {
    if (pendingImage == null || pendingSlot == null) return;
    const km = odometer ? Number(odometer) : undefined;
    doUpload(pendingSlot, pendingImage, km);
    closeOdometerModal();
  };

  return (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>
        {phase === 'pre' ? t.inspection.preTitle : t.inspection.postTitle}
      </Text>
      <Text style={styles.hint}>{t.inspection.hint}</Text>

      {photosQuery.isLoading ? (
        <Text style={styles.hint}>{t.common.loading}</Text>
      ) : (
        <View style={styles.grid}>
          {INSPECTION_SLOTS.map((slot) => {
            const photo = photoForSlot(photosQuery.data, phase, slot);
            const busy = uploadingSlot === slot;
            return (
              <Pressable
                key={slot}
                accessibilityRole="button"
                accessibilityLabel={slotLabel(slot)}
                onPress={() => void pickForSlot(slot)}
                disabled={busy}
                style={styles.cell}
              >
                <View style={styles.cellMedia}>
                  {photo ? (
                    <Image
                      source={photo.image_url}
                      style={styles.cellImage}
                      contentFit="cover"
                      transition={150}
                    />
                  ) : (
                    <View style={styles.cellEmpty}>
                      <Text style={styles.cellPlus}>{busy ? '…' : '＋'}</Text>
                    </View>
                  )}
                  {busy && photo ? (
                    <View style={styles.cellOverlay}>
                      <Text style={styles.cellPlus}>…</Text>
                    </View>
                  ) : null}
                </View>
                <Text style={styles.cellLabel} numberOfLines={1}>
                  {slotLabel(slot)}
                  {isOdometerSlot(slot) && photo?.odometer_km != null
                    ? ` · ${photo.odometer_km} ${t.common.km}`
                    : ''}
                </Text>
              </Pressable>
            );
          })}
        </View>
      )}

      {/* Odometr km so'rovi (ixtiyoriy) */}
      <Modal
        visible={pendingImage != null}
        transparent
        animationType="fade"
        onRequestClose={closeOdometerModal}
      >
        <View style={styles.backdrop}>
          <View style={styles.sheet}>
            <Text style={styles.modalTitle}>{t.inspection.odometerTitle}</Text>
            <TextField
              label={t.inspection.odometerLabel}
              value={odometer}
              onChangeText={(v) => setOdometer(v.replace(/[^\d]/g, ''))}
              keyboardType="number-pad"
              placeholder={t.inspection.odometerPlaceholder}
            />
            <View style={styles.actions}>
              <Button
                title={t.common.cancel}
                variant="secondary"
                onPress={closeOdometerModal}
                style={styles.action}
              />
              <Button
                title={t.inspection.upload}
                onPress={submitOdometer}
                style={styles.action}
              />
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.sm,
  },
  cardTitle: { ...typography.h3, color: palette.text },
  hint: { ...typography.caption, color: palette.textMuted },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  cell: { width: '31%', gap: spacing.xs },
  cellMedia: { position: 'relative' },
  cellImage: {
    width: '100%',
    aspectRatio: 1,
    borderRadius: radius.md,
    backgroundColor: palette.surfaceAlt,
  },
  cellEmpty: {
    width: '100%',
    aspectRatio: 1,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    borderStyle: 'dashed',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: palette.surfaceAlt,
  },
  cellOverlay: {
    ...StyleSheet.absoluteFillObject,
    borderRadius: radius.md,
    backgroundColor: '#0008',
    alignItems: 'center',
    justifyContent: 'center',
  },
  cellPlus: { fontSize: 24, color: palette.primary },
  cellLabel: { ...typography.tiny, color: palette.textMuted, textAlign: 'center' },
  backdrop: {
    flex: 1,
    backgroundColor: '#000A',
    justifyContent: 'center',
    padding: spacing.lg,
  },
  sheet: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    padding: spacing.lg,
    gap: spacing.sm,
  },
  modalTitle: { ...typography.h3, color: palette.text },
  actions: { flexDirection: 'row', gap: spacing.sm },
  action: { flex: 1 },
});
