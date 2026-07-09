import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { authApi, kycApi } from '@/api';
import type { KycProfile } from '@/api/types';
import { useAuthStore } from '@/store/authStore';
import { queryKeys } from '@/lib/queryClient';

export function useKycStatus() {
  return useQuery<KycProfile>({
    queryKey: queryKeys.kyc,
    queryFn: () => kycApi.getKycStatus(),
  });
}

export function useStartMyId() {
  const qc = useQueryClient();
  const setUser = useAuthStore((s) => s.setUser);
  return useMutation({
    mutationFn: () => kycApi.startMyId(),
    onSuccess: async (profile) => {
      qc.setQueryData(queryKeys.kyc, profile);
      // KYC natijasi is_verified/can_rent ga ta'sir qiladi — profilni yangilaymiz.
      try {
        const me = await authApi.getMe();
        setUser(me);
        qc.setQueryData(queryKeys.me, me);
      } catch {
        // e'tiborsiz — profil keyingi ochilishda yangilanadi.
      }
    },
  });
}
