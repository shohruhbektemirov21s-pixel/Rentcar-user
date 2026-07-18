import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';

import { carsApi } from '@/api';
import type {
  Car,
  CreateCarPayload,
  Paginated,
  SearchCarsParams,
  UpdateCarPayload,
} from '@/api/types';
import { nextPageParam } from '@/lib/pagination';
import { queryKeys } from '@/lib/queryClient';

/**
 * Mashinalar qidiruvi — cheksiz paginatsiya (DRF page=N, PAGE_SIZE=20).
 * `enabled=false` bilan so'rovni kechiktirish mumkin (masalan, joylashuv
 * aniqlangunicha — aks holda ikki marta so'rov ketadi).
 */
export function useCars(params: SearchCarsParams, enabled = true) {
  return useInfiniteQuery({
    queryKey: queryKeys.cars(params),
    queryFn: ({ pageParam }) => carsApi.searchCars(params, pageParam),
    initialPageParam: 1,
    getNextPageParam: (lastPage) => nextPageParam(lastPage.next),
    enabled,
  });
}

export function useCar(id: string) {
  return useQuery<Car>({
    queryKey: queryKeys.car(id),
    queryFn: () => carsApi.getCar(id),
    enabled: !!id,
  });
}

// --- Owner amallari -------------------------------------------------------

export function useMyCars() {
  return useQuery<Paginated<Car>>({
    queryKey: queryKeys.myCars,
    queryFn: () => carsApi.getMyCars(),
  });
}

function useInvalidateCars() {
  const qc = useQueryClient();
  return () => {
    qc.invalidateQueries({ queryKey: queryKeys.myCars });
    qc.invalidateQueries({ queryKey: ['cars'] });
  };
}

export function useCreateCar() {
  const invalidate = useInvalidateCars();
  return useMutation({
    mutationFn: (payload: CreateCarPayload) => carsApi.createCar(payload),
    onSuccess: invalidate,
  });
}

export function useUpdateCar(id: string) {
  const qc = useQueryClient();
  const invalidate = useInvalidateCars();
  return useMutation({
    mutationFn: (payload: UpdateCarPayload) => carsApi.updateCar(id, payload),
    onSuccess: (car) => {
      qc.setQueryData(queryKeys.car(id), car);
      invalidate();
    },
  });
}

export function useDeleteCar() {
  const invalidate = useInvalidateCars();
  return useMutation({
    mutationFn: (id: string) => carsApi.deleteCar(id),
    onSuccess: invalidate,
  });
}

export function useUploadPhoto(carId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (photo: { uri: string; name: string; type: string }) =>
      carsApi.uploadCarPhoto(carId, photo),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.car(carId) });
      qc.invalidateQueries({ queryKey: queryKeys.myCars });
    },
  });
}

export function useDeletePhoto(carId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (photoId: string) => carsApi.deleteCarPhoto(carId, photoId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.car(carId) });
      qc.invalidateQueries({ queryKey: queryKeys.myCars });
    },
  });
}
