import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { carsApi } from '@/api';
import type {
  Car,
  CreateCarPayload,
  Paginated,
  SearchCarsParams,
  UpdateCarPayload,
} from '@/api/types';
import { queryKeys } from '@/lib/queryClient';

export function useCars(params: SearchCarsParams) {
  return useQuery<Paginated<Car>>({
    queryKey: queryKeys.cars(params),
    queryFn: () => carsApi.searchCars(params),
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
