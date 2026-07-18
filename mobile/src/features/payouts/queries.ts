import { useInfiniteQuery } from '@tanstack/react-query';

import { payoutsApi } from '@/api';
import { nextPageParam } from '@/lib/pagination';
import { queryKeys } from '@/lib/queryClient';

/** Owner payoutlari ro'yxati (M7.3) — cheksiz paginatsiya (DRF page=N). */
export function usePayouts() {
  return useInfiniteQuery({
    queryKey: queryKeys.payouts,
    queryFn: ({ pageParam }) => payoutsApi.listPayouts(pageParam),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => nextPageParam(lastPage.next),
  });
}
