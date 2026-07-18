/**
 * Backend DRF serializerlariga 1:1 mos keladigan DTO tiplari.
 * Pul maydonlari string (DecimalField), sanalar ISO string.
 */

export type Role = 'renter' | 'owner' | 'admin';

export interface User {
  id: string;
  phone: string;
  full_name: string;
  role: Role;
  is_verified: boolean;
  can_rent: boolean;
  created_at: string;
}

export type MyIdStatus = 'pending' | 'processing' | 'verified' | 'failed' | string;

export interface KycProfile {
  myid_status: MyIdStatus;
  license_verified: boolean;
  passport_no: string; // maskalangan: "***1234"
  license_no: string; // maskalangan
  verified_at: string | null;
}

export type CarStatus = 'available' | 'rented' | 'maintenance' | 'hidden';

export interface CarPhoto {
  id: string;
  image: string; // to'liq yoki nisbiy URL
  order: number;
}

export interface CarOwner {
  // Telefon ataylab yo'q: backend listing'da kontakt qaytarmaydi (PII);
  // aloqa — booking chati orqali.
  id: string;
  full_name: string;
}

export type FuelPolicy = 'full_to_full' | 'same_level';

export interface Car {
  id: string;
  owner: CarOwner;
  brand: string;
  model: string;
  year: number;
  plate_number: string;
  price_per_day: string;
  deposit_amount: string | null;
  effective_deposit: string;
  latitude: number | null;
  longitude: number | null;
  address: string;
  description: string;
  status: CarStatus;
  photos: CarPhoto[];
  distance_m: number | null;
  /** Renterlar sharhlari o'rtachasi, 1 kasr ("4.7"); sharh bo'lmasa null (M7). */
  rating_avg: string | null;
  rating_count: number;
  /** Kunlik km limiti; null = cheksiz (M7). */
  km_limit_per_day: number | null;
  fuel_policy: FuelPolicy;
  /** Faqat mashina egasining o'ziga qaytariladi (hujjat ma'lumoti). */
  tech_passport_no?: string;
  created_at: string;
}

export type BookingStatus =
  | 'pending'
  | 'confirmed'
  | 'active'
  | 'returned'
  | 'completed'
  | 'cancelled';

export type DepositStatus = 'none' | 'held' | 'captured' | 'released';

export interface PaymentBrief {
  deposit_status: DepositStatus;
  deposit_amount: string;
  deposit_captured: string;
  rent_status: string;
}

export interface BookingCar {
  id: string;
  brand: string;
  model: string;
  plate_number: string;
}

export interface Booking {
  id: string;
  renter: string;
  car: BookingCar;
  start_date: string;
  end_date: string;
  days: number;
  total_price: string;
  deposit_amount: string;
  status: BookingStatus;
  payment: PaymentBrief | null;
  created_at: string;
}

// --- Chat (M4) ------------------------------------------------------------

export interface ChatMessage {
  id: string;
  room: string;
  sender: string;
  text: string;
  image_url: string | null;
  is_read: boolean;
  created_at: string;
}

export interface ChatPeer {
  id: string;
  full_name: string;
  phone: string;
}

export interface ChatRoomCar {
  brand: string;
  model: string;
  plate_number: string;
}

export interface ChatLastMessage {
  text: string;
  created_at: string;
  sender: string;
}

export interface ChatRoom {
  id: string;
  booking: string;
  peer: ChatPeer;
  car: ChatRoomCar;
  last_message: ChatLastMessage | null;
  unread_count: number;
  created_at: string;
}

/** WebSocket'dan keladigan server hodisalari (kontrakt). */
export type ChatSocketEvent =
  | { type: 'message'; message: ChatMessage }
  | { type: 'read'; by: string };

// --- Dispute (M5 + M7 type/photo) ------------------------------------------

export type DisputeStatus =
  | 'pending'
  | 'resolved_release'
  | 'resolved_capture'
  | 'rejected';

export type DisputeType = 'deposit' | 'damage' | 'service' | 'other';

export interface Dispute {
  id: string;
  booking: string;
  opened_by: string;
  reason: string;
  type: DisputeType;
  image_url: string | null;
  status: DisputeStatus;
  resolution: string;
  resolved_at: string | null;
  created_at: string;
}

// --- Review (M7.1) ----------------------------------------------------------

export interface ReviewAuthor {
  id: string;
  full_name: string;
}

export interface Review {
  id: string;
  booking: string;
  author: ReviewAuthor;
  rating: number;
  text: string;
  created_at: string;
}

// --- InspectionPhoto (M7.2) --------------------------------------------------

export type InspectionPhase = 'pre' | 'post';

export interface InspectionPhoto {
  id: string;
  phase: InspectionPhase;
  /** 1–6: old, orqa, chap, o'ng, salon, odometr. */
  slot: number;
  image_url: string;
  odometer_km: number | null;
  uploaded_by: string;
  created_at: string;
}

// --- Payout (M7.3) -----------------------------------------------------------

export type PayoutStatus = 'pending' | 'paid';

export interface Payout {
  id: string;
  booking: string;
  gross_amount: string;
  commission_amount: string;
  net_amount: string;
  status: PayoutStatus;
  paid_at: string | null;
  created_at: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface TokenPair {
  access: string;
  refresh: string;
}

export interface AuthResponse extends TokenPair {
  user: User;
}

/** Backend yagona xato formati: {"error": {code, message, details}} */
export interface ApiErrorBody {
  error: {
    code: string;
    message: string | string[] | null;
    details: unknown;
  };
}

// --- So'rov (request) yuklari ---------------------------------------------

export interface SearchCarsParams {
  lat?: number;
  lng?: number;
  radius?: number;
  brand?: string;
  price_min?: number;
  price_max?: number;
}

export interface CreateCarPayload {
  brand: string;
  model: string;
  year: number;
  plate_number: string;
  price_per_day: string;
  deposit_amount?: string | null;
  lat: number;
  lng: number;
  address?: string;
  description?: string;
  km_limit_per_day?: number | null;
  fuel_policy?: FuelPolicy;
  tech_passport_no?: string;
}

export type UpdateCarPayload = Partial<CreateCarPayload> & { status?: CarStatus };

export interface CreateBookingPayload {
  car: string;
  start_date: string;
  end_date: string;
}

export interface CreateIncidentPayload {
  type: 'damage' | 'fine';
  amount: string;
  description?: string;
}

export interface CreateReviewPayload {
  rating: number;
  text?: string;
}

/** RN FormData fayl obyekti: {uri, name, type}. */
export interface UploadFile {
  uri: string;
  name: string;
  type: string;
}

export interface UploadInspectionPhotoPayload {
  phase: InspectionPhase;
  slot: number;
  image: UploadFile;
  odometer_km?: number | null;
}
