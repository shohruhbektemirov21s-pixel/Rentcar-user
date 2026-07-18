import { Image } from 'expo-image';
import * as ImagePicker from 'expo-image-picker';
import { useEffect, useState } from 'react';
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { toApiError } from '@/api';
import type { CarStatus, FuelPolicy } from '@/api/types';
import { Button } from '@/components/Button';
import { ErrorView, Loading } from '@/components/StateViews';
import { TextField } from '@/components/TextField';
import {
  useCar,
  useCreateCar,
  useDeleteCar,
  useDeletePhoto,
  useUpdateCar,
  useUploadPhoto,
} from '@/features/cars/queries';
import { t } from '@/lib/i18n';
import { carStatusMeta, fuelPolicyLabels, ownerEditableStatuses } from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';
import { useLocation } from '@/lib/useLocation';

interface Coords {
  lat: number;
  lng: number;
}

export function CarFormScreen({ route, navigation }: RootStackScreenProps<'CarForm'>) {
  const carId = route.params.carId;
  const editing = !!carId;

  const carQuery = useCar(carId ?? '');
  const createCar = useCreateCar();
  const updateCar = useUpdateCar(carId ?? '');
  const deleteCar = useDeleteCar();
  const uploadPhoto = useUploadPhoto(carId ?? '');
  const deletePhoto = useDeletePhoto(carId ?? '');

  const { coords: deviceCoords } = useLocation();

  const [brand, setBrand] = useState('');
  const [model, setModel] = useState('');
  const [year, setYear] = useState('');
  const [plate, setPlate] = useState('');
  const [price, setPrice] = useState('');
  const [deposit, setDeposit] = useState('');
  const [address, setAddress] = useState('');
  const [description, setDescription] = useState('');
  const [coords, setCoords] = useState<Coords | null>(null);
  const [status, setStatus] = useState<CarStatus>('available');
  // M7.5 maydonlari
  const [kmLimit, setKmLimit] = useState('');
  const [fuelPolicy, setFuelPolicy] = useState<FuelPolicy>('full_to_full');
  const [techPassport, setTechPassport] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [yearError, setYearError] = useState<string | null>(null);

  // Tahrirlashda mavjud qiymatlarni yuklaymiz.
  const car = carQuery.data;
  useEffect(() => {
    if (!editing || !car) return;
    setBrand(car.brand);
    setModel(car.model);
    setYear(String(car.year));
    setPlate(car.plate_number);
    setPrice(String(Math.round(Number(car.price_per_day))));
    setDeposit(car.deposit_amount ? String(Math.round(Number(car.deposit_amount))) : '');
    setAddress(car.address);
    setDescription(car.description);
    setStatus(car.status);
    setKmLimit(car.km_limit_per_day != null ? String(car.km_limit_per_day) : '');
    setFuelPolicy(car.fuel_policy);
    setTechPassport(car.tech_passport_no ?? '');
    if (car.latitude != null && car.longitude != null) {
      setCoords({ lat: car.latitude, lng: car.longitude });
    }
  }, [editing, car]);

  useEffect(() => {
    navigation.setOptions({ title: editing ? t.owner.editCar : t.owner.addCar });
  }, [editing, navigation]);

  if (editing && carQuery.isLoading) return <Loading />;
  // Tahrirlashda mashina yuklanmasa — bo'sh forma emas, xato + retry ko'rsatamiz.
  if (editing && carQuery.isError) {
    return <ErrorView error={carQuery.error} onRetry={() => carQuery.refetch()} />;
  }

  const useDeviceLocation = () => {
    if (deviceCoords) setCoords(deviceCoords);
  };

  const pickPhoto = async () => {
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) {
      Alert.alert(t.common.error, 'Galereyaga ruxsat berilmadi');
      return;
    }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
      quality: 0.7,
    });
    if (result.canceled || !result.assets[0]) return;
    const asset = result.assets[0];
    uploadPhoto.mutate(
      {
        uri: asset.uri,
        name: asset.fileName ?? `photo_${Date.now()}.jpg`,
        type: asset.mimeType ?? 'image/jpeg',
      },
      { onError: (err) => setError(toApiError(err).message) },
    );
  };

  const validate = (): boolean => {
    if (!brand.trim() || !model.trim() || !year || !plate.trim() || !price) {
      setError(t.owner.requiredFields);
      return false;
    }
    // Yil haqiqatga yaqin oraliqda bo'lishi kerak (1980..keyingi yil).
    const maxYear = new Date().getFullYear() + 1;
    const yearNum = Number(year);
    if (yearNum < 1980 || yearNum > maxYear) {
      setYearError(t.owner.yearInvalid(maxYear));
      return false;
    }
    if (!coords) {
      setError(t.owner.locationNeeded);
      return false;
    }
    return true;
  };

  const onSubmit = () => {
    setError(null);
    setYearError(null);
    if (!validate() || !coords) return;

    const base = {
      brand: brand.trim(),
      model: model.trim(),
      year: Number(year),
      plate_number: plate.trim(),
      price_per_day: price,
      deposit_amount: deposit ? deposit : null,
      lat: coords.lat,
      lng: coords.lng,
      address: address.trim(),
      description: description.trim(),
      km_limit_per_day: kmLimit ? Number(kmLimit) : null,
      fuel_policy: fuelPolicy,
      tech_passport_no: techPassport.trim(),
    };

    if (editing) {
      updateCar.mutate(
        { ...base, status },
        {
          // Yaratishdagi kabi muvaffaqiyatda ekrandan chiqamiz — foydalanuvchi
          // saqlangani haqida aniq signal oladi.
          onSuccess: () => navigation.goBack(),
          onError: (err) => setError(toApiError(err).message),
        },
      );
    } else {
      createCar.mutate(base, {
        onSuccess: (newCar) => {
          // Yaratildi → tahrirlash rejimiga o'tamiz (endi rasm qo'shsa bo'ladi).
          navigation.replace('CarForm', { carId: newCar.id });
        },
        onError: (err) => setError(toApiError(err).message),
      });
    }
  };

  const onDelete = () => {
    if (!carId) return;
    Alert.alert(t.owner.deleteBtn, t.owner.deleteConfirm, [
      { text: t.common.cancel, style: 'cancel' },
      {
        text: t.owner.deleteBtn,
        style: 'destructive',
        onPress: () =>
          deleteCar.mutate(carId, {
            onSuccess: () => navigation.goBack(),
            onError: (err) => setError(toApiError(err).message),
          }),
      },
    ]);
  };

  // Rasm o'chirishdan oldin tasdiq so'raymiz — bexosdan bosishdan himoya.
  const onDeletePhoto = (photoId: string) => {
    Alert.alert(t.owner.photoDeleteTitle, t.owner.photoDeleteConfirm, [
      { text: t.common.cancel, style: 'cancel' },
      {
        text: t.owner.photoDeleteBtn,
        style: 'destructive',
        onPress: () =>
          deletePhoto.mutate(photoId, {
            onError: (err) => setError(toApiError(err).message),
          }),
      },
    ]);
  };

  const photos = car?.photos ?? [];

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scroll} showsVerticalScrollIndicator={false}>
        <View style={styles.row2}>
          <View style={styles.col}>
            <TextField label={t.owner.brand} value={brand} onChangeText={setBrand} placeholder={t.owner.brandPh} />
          </View>
          <View style={styles.col}>
            <TextField label={t.owner.model} value={model} onChangeText={setModel} placeholder={t.owner.modelPh} />
          </View>
        </View>

        <View style={styles.row2}>
          <View style={styles.col}>
            <TextField
              label={t.owner.year}
              value={year}
              onChangeText={(v) => {
                setYear(v.replace(/[^\d]/g, '').slice(0, 4));
                if (yearError) setYearError(null);
              }}
              keyboardType="number-pad"
              placeholder="2020"
              error={yearError}
            />
          </View>
          <View style={styles.col}>
            <TextField label={t.owner.plate} value={plate} onChangeText={setPlate} placeholder={t.owner.platePh} autoCapitalize="characters" />
          </View>
        </View>

        <TextField
          label={`${t.owner.pricePerDay} (${t.common.somm})`}
          value={price}
          onChangeText={(v) => setPrice(v.replace(/[^\d]/g, ''))}
          keyboardType="number-pad"
          placeholder="150000"
        />
        <TextField
          label={`${t.owner.depositManual} (${t.common.somm})`}
          value={deposit}
          onChangeText={(v) => setDeposit(v.replace(/[^\d]/g, ''))}
          keyboardType="number-pad"
          placeholder="0"
          hint={t.owner.depositHint}
        />
        <TextField
          label={`${t.owner.kmLimit} (${t.common.km})`}
          value={kmLimit}
          onChangeText={(v) => setKmLimit(v.replace(/[^\d]/g, ''))}
          keyboardType="number-pad"
          placeholder="200"
          hint={t.owner.kmLimitHint}
        />

        {/* Yoqilg'i siyosati (M7.5) */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{t.owner.fuelPolicy}</Text>
          <View style={styles.chipRow}>
            {(Object.keys(fuelPolicyLabels) as FuelPolicy[]).map((fp) => (
              <Pressable
                key={fp}
                accessibilityRole="button"
                accessibilityState={{ selected: fuelPolicy === fp }}
                onPress={() => setFuelPolicy(fp)}
                style={[styles.chip, fuelPolicy === fp && styles.chipActive]}
              >
                <Text style={[styles.chipText, fuelPolicy === fp && styles.chipTextActive]}>
                  {fuelPolicyLabels[fp]}
                </Text>
              </Pressable>
            ))}
          </View>
        </View>

        <TextField
          label={t.owner.techPassport}
          value={techPassport}
          onChangeText={setTechPassport}
          placeholder={t.owner.techPassportPh}
          autoCapitalize="characters"
          maxLength={20}
        />
        <TextField label={t.owner.address} value={address} onChangeText={setAddress} placeholder={t.owner.addressPh} />
        <TextField
          label={t.owner.description}
          value={description}
          onChangeText={setDescription}
          placeholder={t.owner.descriptionPh}
          multiline
          style={styles.textarea}
        />

        {/* Joylashuv */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{t.owner.location}</Text>
          {coords ? (
            <Text style={styles.coords}>
              {t.owner.locationSet}: {coords.lat.toFixed(5)}, {coords.lng.toFixed(5)}
            </Text>
          ) : (
            <Text style={styles.coordsMuted}>{t.owner.locationNeeded}</Text>
          )}
          <Button
            title={t.owner.useMyLocation}
            variant="secondary"
            onPress={useDeviceLocation}
            disabled={!deviceCoords}
          />
        </View>

        {/* Status — faqat tahrirlashda */}
        {editing ? (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>{t.owner.status}</Text>
            <View style={styles.chipRow}>
              {ownerEditableStatuses.map((s) => (
                <Pressable
                  key={s}
                  onPress={() => setStatus(s)}
                  style={[styles.chip, status === s && styles.chipActive]}
                >
                  <Text style={[styles.chipText, status === s && styles.chipTextActive]}>
                    {carStatusMeta[s].label}
                  </Text>
                </Pressable>
              ))}
            </View>
          </View>
        ) : null}

        {/* Rasmlar */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{t.owner.photos}</Text>
          {editing ? (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.photoRow}>
              {photos.map((p) => (
                <View key={p.id} style={styles.photoWrap}>
                  <Image source={p.image} style={styles.photo} contentFit="cover" />
                  <Pressable
                    accessibilityRole="button"
                    style={styles.photoDelete}
                    onPress={() => onDeletePhoto(p.id)}
                    hitSlop={8}
                  >
                    <Text style={styles.photoDeleteText}>✕</Text>
                  </Pressable>
                </View>
              ))}
              <Pressable style={styles.addPhoto} onPress={pickPhoto} disabled={uploadPhoto.isPending}>
                <Text style={styles.addPhotoText}>{uploadPhoto.isPending ? '…' : '＋'}</Text>
              </Pressable>
            </ScrollView>
          ) : (
            <Text style={styles.coordsMuted}>{t.owner.saveFirst}</Text>
          )}
        </View>

        {error ? <Text style={styles.error}>{error}</Text> : null}

        {editing ? (
          <Button
            title={t.owner.deleteBtn}
            variant="ghost"
            onPress={onDelete}
            loading={deleteCar.isPending}
          />
        ) : null}
      </ScrollView>

      <View style={styles.footer}>
        <Button
          title={editing ? t.owner.saveBtn : t.owner.createBtn}
          onPress={onSubmit}
          loading={createCar.isPending || updateCar.isPending}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  scroll: { padding: spacing.lg, paddingBottom: spacing.xl },
  row2: { flexDirection: 'row', gap: spacing.md },
  col: { flex: 1 },
  textarea: { height: 96, paddingTop: spacing.md, textAlignVertical: 'top' },
  section: { marginBottom: spacing.lg, gap: spacing.sm },
  sectionTitle: { ...typography.h3, color: palette.text },
  coords: { ...typography.body, color: palette.success },
  coordsMuted: { ...typography.body, color: palette.textMuted },
  chipRow: { flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap' },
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
  photoRow: { gap: spacing.sm, paddingVertical: spacing.xs },
  photoWrap: { position: 'relative' },
  photo: { width: 96, height: 96, borderRadius: radius.md, backgroundColor: palette.surfaceAlt },
  photoDelete: {
    position: 'absolute',
    top: -6,
    right: -6,
    backgroundColor: palette.danger,
    width: 24,
    height: 24,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  photoDeleteText: { color: palette.onPrimary, fontSize: 12, fontWeight: '700' },
  addPhoto: {
    width: 96,
    height: 96,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    borderStyle: 'dashed',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: palette.surface,
  },
  addPhotoText: { fontSize: 28, color: palette.primary },
  error: { ...typography.caption, color: palette.danger, textAlign: 'center', marginBottom: spacing.sm },
  footer: {
    padding: spacing.lg,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.surface,
  },
});
