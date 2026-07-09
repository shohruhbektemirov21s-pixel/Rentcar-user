import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { disputesApi } from '@/api';
import type { Dispute, Paginated } from '@/api/types';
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
    mutationFn: (reason: string) => disputesApi.openDispute(bookingId, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.disputes });
      qc.invalidateQueries({ queryKey: queryKeys.booking(bookingId) });
    },
  });
}
