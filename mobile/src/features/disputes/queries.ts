import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { disputesApi } from '@/api';
import type { Dispute, DisputeType, Paginated } from '@/api/types';
import { queryKeys } from '@/lib/queryClient';

export function useDisputes() {
  return useQuery<Paginated<Dispute>>({
    queryKey: queryKeys.disputes,
    queryFn: () => disputesApi.listDisputes(),
  });
}

export function useOpenDispute(bookingId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ reason, type }: { reason: string; type: DisputeType }) =>
      disputesApi.openDispute(bookingId, reason, type),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.disputes });
      qc.invalidateQueries({ queryKey: queryKeys.booking(bookingId) });
    },
  });
}
