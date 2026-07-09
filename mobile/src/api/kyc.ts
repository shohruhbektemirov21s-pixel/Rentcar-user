import { api } from './client';
import type { KycProfile } from './types';

export async function getKycStatus(): Promise<KycProfile> {
  const { data } = await api.get<KycProfile>('/kyc/status');
  return data;
}

export async function startMyId(): Promise<KycProfile> {
  const { data } = await api.post<KycProfile>('/kyc/myid/start');
  return data;
}
