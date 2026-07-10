import type { NativeStackScreenProps } from '@react-navigation/native-stack';
import type { BottomTabScreenProps } from '@react-navigation/bottom-tabs';
import type { CompositeScreenProps } from '@react-navigation/native';

export type RootStackParamList = {
  // Auth oqimi
  Phone: undefined;
  Otp: { phone: string; debugCode?: string };
  // Ilova oqimi
  Main: undefined;
  CarDetail: { carId: string };
  CreateBooking: { carId: string };
  BookingDetail: { bookingId: string };
  Kyc: undefined;
  // Chat oqimi (M4)
  ChatRoom: { roomId: string; title?: string };
  // Owner oqimi
  MyCars: undefined;
  CarForm: { carId?: string };
  // Payoutlar (M7.3) — owner uchun
  Payouts: undefined;
};

export type MainTabsParamList = {
  Home: undefined;
  Bookings: undefined;
  Chat: undefined;
  Profile: undefined;
};

export type RootStackScreenProps<T extends keyof RootStackParamList> = NativeStackScreenProps<
  RootStackParamList,
  T
>;

export type MainTabScreenProps<T extends keyof MainTabsParamList> = CompositeScreenProps<
  BottomTabScreenProps<MainTabsParamList, T>,
  NativeStackScreenProps<RootStackParamList>
>;

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace ReactNavigation {
    // eslint-disable-next-line @typescript-eslint/no-empty-object-type
    interface RootParamList extends RootStackParamList {}
  }
}
