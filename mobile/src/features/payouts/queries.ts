import { useQuery } from '@tanstack/react-query';

import { payoutsApi } from '@/api';
import type { Paginated, Payout } from '@/api/types';
import { queryKeys } from '@/lib/queryClient';

/** Owner payoutlari ro'yxati (M7.3). */
export function usePayouts() {
  return useQuery<Paginated<Payout>>({
    queryKey: queryKeys.payouts,
    queryFn: () => payoutsApi.listPayouts(),
  });
}
