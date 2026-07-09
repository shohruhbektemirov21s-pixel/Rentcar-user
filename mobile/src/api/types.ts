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
  id: string;
  full_name: string;
  phone: string;
}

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

// --- Dispute (M5) ---------------------------------------------------------

export type DisputeStatus =
  | 'pending'
  | 'resolved_release'
  | 'resolved_capture'
  | 'rejected';

export interface Dispute {
  id: string;
  booking: string;
  opened_by: string;
  reason: string;
  status: DisputeStatus;
  resolution: string;
  resolved_at: string | null;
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
