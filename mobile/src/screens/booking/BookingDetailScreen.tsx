import { useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { toApiError } from '@/api';
import type { DisputeType } from '@/api/types';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { DisputeModal } from '@/components/DisputeModal';
import { ErrorView, Loading } from '@/components/StateViews';
import { IncidentModal } from '@/components/IncidentModal';
import { ReviewModal } from '@/components/ReviewModal';
import {
  useAddIncident,
  useBooking,
  useBookingTransition,
} from '@/features/bookings/queries';
import { useOpenRoom } from '@/features/chat/queries';
import { useDisputes, useOpenDispute } from '@/features/disputes/queries';
import { useCreateReview } from '@/features/reviews/queries';
import { formatDate, formatSom } from '@/lib/format';
import { t } from '@/lib/i18n';
import { inspectionPhaseForStatus } from '@/lib/inspection';
import {
  bookingActions,
  bookingStatusMeta,
  canOpenDispute,
  depositStatusMeta,
  disputeStatusMeta,
} from '@/lib/status';
import { palette, radius, spacing, typography } from '@/lib/theme';
import type { RootStackScreenProps } from '@/navigation/types';
import { useAuthStore } from '@/store/authStore';

import { InspectionSection } from './InspectionSection';

export function BookingDetailScreen(props: RootStackScreenProps<'BookingDetail'>) {
  // key={bookingId}: push boshqa bookingni ochsa, param yangilanadi — keyed
  // remount lokal holatni (error/reviewed/modallar) eski bookingdan tozalaydi.
  return <BookingDetailContent key={props.route.params.bookingId} {...props} />;
}

function BookingDetailContent({ route, navigation }: RootStackScreenProps<'BookingDetail'>) {
  const { bookingId } = route.params;
  const currentUserId = useAuthStore((s) => s.user?.id);
  const query = useBooking(bookingId);
  const transition = useBookingTransition(bookingId);
  const addIncident = useAddIncident(bookingId);
  const openRoom = useOpenRoom();
  const disputesQuery = useDisputes();
  const openDispute = useOpenDispute(bookingId);
  const createReview = useCreateReview(bookingId, query.data?.car.id);

  const [error, setError] = useState<string | null>(null);
  const [incidentOpen, setIncidentOpen] = useState(false);
  const [disputeOpen, setDisputeOpen] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);
  // Sharh yuborilgach (yoki backend already_reviewed desa) tugma yashiriladi.
  const [reviewed, setReviewed] = useState(false);

  if (query.isLoading) return <Loading />;
  if (query.isError || !query.data) {
    return <ErrorView error={query.error} onRetry={() => query.refetch()} />;
  }

  const booking = query.data;
  const statusMeta = bookingStatusMeta[booking.status];
  const payment = booking.payment;

  // Bookingni faqat ishtirokchilar ko'ra oladi — renter bo'lmasa, demak owner.
  const isRenter = booking.renter === currentUserId;
  const actions = bookingActions(booking.status, isRenter ? 'renter' : 'owner');
  const myDispute = disputesQuery.data?.results.find((d) => d.booking === bookingId);
  const canDispute =
    isRenter && canOpenDispute(booking.status, payment?.deposit_status) && !myDispute;
  const canReview = booking.status === 'completed' && !reviewed;
  const inspectionPhase = inspectionPhaseForStatus(booking.status);

  const run = (action: 'confirm' | 'start' | 'return' | 'cancel') => {
    setError(null);
    transition.mutate(action, { onError: (err) => setError(toApiError(err).message) });
  };

  const openChat = () => {
    setError(null);
    openRoom.mutate(bookingId, {
      onSuccess: (room) =>
        navigation.navigate('ChatRoom', {
          roomId: room.id,
          title: `${booking.car.brand} ${booking.car.model}`,
        }),
      onError: (err) => setError(toApiError(err).message),
    });
  };

  const submitDispute = (reason: string, type: DisputeType) => {
    setError(null);
    openDispute.mutate(
      { reason, type },
      {
        onSuccess: () => setDisputeOpen(false),
        onError: (err) => setError(toApiError(err).message),
      },
    );
  };

  const submitReview = (rating: number, text: string) => {
    setError(null);
    createReview.mutate(
      { rating, text },
      {
        onSuccess: () => {
          setReviewed(true);
          setReviewOpen(false);
        },
        onError: (err) => {
          const apiErr = toApiError(err);
          if (apiErr.code === 'already_reviewed') {
            // Allaqachon sharh yozilgan — tugmani xuddi muvaffaqiyatdek yashiramiz.
            setReviewed(true);
            setReviewOpen(false);
            return;
          }
          setError(apiErr.message);
        },
      },
    );
  };

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.scroll} showsVerticalScrollIndicator={false}>
        <View style={styles.headerRow}>
          <Text style={styles.carName}>
            {booking.car.brand} {booking.car.model}
          </Text>
          <Badge label={statusMeta.label} tone={statusMeta.tone} />
        </View>
        <Text style={styles.plate}>{booking.car.plate_number}</Text>

        <View style={styles.card}>
          <Row label={t.booking.startDate} value={formatDate(booking.start_date)} />
          <Row label={t.booking.endDate} value={formatDate(booking.end_date)} />
          <Row label={t.common.days} value={`${booking.days} ${t.common.days}`} />
          <View style={styles.divider} />
          <Row label={t.booking.total} value={formatSom(booking.total_price)} strong />
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>{t.car.deposit}</Text>
          {payment ? (
            <>
              <View style={styles.depositRow}>
                <Text style={styles.depositAmount}>{formatSom(payment.deposit_amount)}</Text>
                <Badge
                  label={depositStatusMeta[payment.deposit_status].label}
                  tone={depositStatusMeta[payment.deposit_status].tone}
                />
              </View>
              {Number(payment.deposit_captured) > 0 ? (
                <Row
                  label={t.deposit.captured}
                  value={formatSom(payment.deposit_captured)}
                />
              ) : null}
            </>
          ) : (
            <Text style={styles.muted}>{formatSom(booking.deposit_amount)}</Text>
          )}
        </View>

        {inspectionPhase ? (
          <InspectionSection
            bookingId={bookingId}
            phase={inspectionPhase}
            onError={setError}
          />
        ) : null}

        {myDispute ? (
          <View style={styles.card}>
            <View style={styles.headerRow}>
              <Text style={styles.cardTitle}>{t.dispute.existing}</Text>
              <Badge
                label={disputeStatusMeta[myDispute.status].label}
                tone={disputeStatusMeta[myDispute.status].tone}
              />
            </View>
            <Text style={styles.muted}>{myDispute.reason}</Text>
            {myDispute.resolution ? (
              <>
                <View style={styles.divider} />
                <Text style={styles.rowLabel}>{t.dispute.resolution}</Text>
                <Text style={styles.rowValue}>{myDispute.resolution}</Text>
              </>
            ) : null}
          </View>
        ) : null}

        {error ? <Text style={styles.error}>{error}</Text> : null}
      </ScrollView>

      <View style={styles.footer}>
        <Button
          title={t.chat.openChat}
          variant="secondary"
          onPress={openChat}
          loading={openRoom.isPending}
        />
        {canReview ? (
          <Button title={t.review.rate} onPress={() => setReviewOpen(true)} />
        ) : null}
        {canDispute ? (
          <Button
            title={t.dispute.open}
            variant="danger"
            onPress={() => setDisputeOpen(true)}
          />
        ) : null}
        {actions.confirm ? (
          <Button title={t.booking.confirm} onPress={() => run('confirm')} loading={transition.isPending} />
        ) : null}
        {actions.start ? (
          <Button title={t.booking.start} onPress={() => run('start')} loading={transition.isPending} />
        ) : null}
        {actions.return ? (
          <Button title={t.booking.return} onPress={() => run('return')} loading={transition.isPending} />
        ) : null}
        {actions.incident ? (
          <Button
            title={t.booking.addIncident}
            variant="secondary"
            onPress={() => setIncidentOpen(true)}
          />
        ) : null}
        {actions.cancel ? (
          <Button
            title={t.booking.cancelBooking}
            variant="danger"
            onPress={() => run('cancel')}
            loading={transition.isPending}
          />
        ) : null}
      </View>

      <IncidentModal
        visible={incidentOpen}
        submitting={addIncident.isPending}
        onClose={() => setIncidentOpen(false)}
        onSubmit={(payload) => {
          setError(null);
          addIncident.mutate(payload, {
            onSuccess: () => setIncidentOpen(false),
            onError: (err) => setError(toApiError(err).message),
          });
        }}
      />

      <DisputeModal
        visible={disputeOpen}
        submitting={openDispute.isPending}
        onClose={() => setDisputeOpen(false)}
        onSubmit={submitDispute}
      />

      <ReviewModal
        visible={reviewOpen}
        submitting={createReview.isPending}
        onClose={() => setReviewOpen(false)}
        onSubmit={submitReview}
      />
    </View>
  );
}

function Row({
  label,
  value,
  strong,
}: {
  label: string;
  value: string;
  strong?: boolean;
}) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={[styles.rowValue, strong && styles.strong]}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: palette.bg },
  scroll: { padding: spacing.lg, gap: spacing.md },
  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  carName: { ...typography.h2, color: palette.text, flex: 1, marginRight: spacing.sm },
  plate: { ...typography.body, color: palette.textMuted, marginTop: -spacing.xs },
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: palette.border,
    padding: spacing.md,
    gap: spacing.sm,
  },
  cardTitle: { ...typography.h3, color: palette.text },
  row: { flexDirection: 'row', justifyContent: 'space-between' },
  rowLabel: { ...typography.body, color: palette.textMuted },
  rowValue: { ...typography.bodyBold, color: palette.text },
  strong: { ...typography.h3, color: palette.primary },
  divider: { height: 1, backgroundColor: palette.border },
  depositRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  depositAmount: { ...typography.h3, color: palette.text },
  muted: { ...typography.body, color: palette.textMuted },
  error: { ...typography.caption, color: palette.danger, textAlign: 'center' },
  footer: {
    padding: spacing.lg,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.surface,
    gap: spacing.sm,
  },
});
