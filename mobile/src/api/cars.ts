import { api } from './client';
import type {
  Car,
  CarPhoto,
  CreateCarPayload,
  Paginated,
  SearchCarsParams,
  UpdateCarPayload,
} from './types';

/**
 * Yaqin-atrofdagi / barcha bo'sh mashinalar. lat+lng berilsa geo-qidiruv.
 * `page` — DRF PageNumberPagination sahifasi (1'dan boshlanadi).
 */
export async function searchCars(
  params: SearchCarsParams,
  page = 1,
): Promise<Paginated<Car>> {
  const query: Record<string, string> = { page: String(page) };
  if (params.lat != null && params.lng != null) {
    query.lat = String(params.lat);
    query.lng = String(params.lng);
    query.radius = String(params.radius ?? 5);
  }
  if (params.brand) query.brand = params.brand;
  if (params.price_min != null) query.price_min = String(params.price_min);
  if (params.price_max != null) query.price_max = String(params.price_max);

  const { data } = await api.get<Paginated<Car>>('/cars', { params: query });
  return data;
}

export async function getCar(id: string): Promise<Car> {
  const { data } = await api.get<Car>(`/cars/${id}`);
  return data;
}

// --- Owner (mashina egasi) amallari ---------------------------------------

/** Joriy foydalanuvchining barcha mashinalari (har qanday statusda). */
export async function getMyCars(): Promise<Paginated<Car>> {
  const { data } = await api.get<Paginated<Car>>('/cars/mine');
  return data;
}

export async function createCar(payload: CreateCarPayload): Promise<Car> {
  const { data } = await api.post<Car>('/cars', payload);
  return data;
}

export async function updateCar(id: string, payload: UpdateCarPayload): Promise<Car> {
  const { data } = await api.patch<Car>(`/cars/${id}`, payload);
  return data;
}

export async function deleteCar(id: string): Promise<void> {
  await api.delete(`/cars/${id}`);
}

/** Galereyadan tanlangan rasmni yuklaydi (multipart). */
export async function uploadCarPhoto(
  carId: string,
  photo: { uri: string; name: string; type: string },
  order = 0,
): Promise<CarPhoto> {
  const form = new FormData();
  // React Native FormData fayl obyekti: {uri, name, type}.
  form.append('image', photo as unknown as Blob);
  form.append('order', String(order));
  const { data } = await api.post<CarPhoto>(`/cars/${carId}/photos`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function deleteCarPhoto(carId: string, photoId: string): Promise<void> {
  await api.delete(`/cars/${carId}/photos`, { params: { photo_id: photoId } });
}
