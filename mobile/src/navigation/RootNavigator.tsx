import { DarkTheme, NavigationContainer, type Theme } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';

import { ErrorView, Loading } from '@/components/StateViews';
import { t } from '@/lib/i18n';
import { palette } from '@/lib/theme';
import { PhoneScreen } from '@/screens/auth/PhoneScreen';
import { OtpScreen } from '@/screens/auth/OtpScreen';
import { CarDetailScreen } from '@/screens/home/CarDetailScreen';
import { CreateBookingScreen } from '@/screens/booking/CreateBookingScreen';
import { BookingDetailScreen } from '@/screens/booking/BookingDetailScreen';
import { ChatScreen } from '@/screens/chat/ChatScreen';
import { KycScreen } from '@/screens/profile/KycScreen';
import { PayoutsScreen } from '@/screens/profile/PayoutsScreen';
import { MyCarsScreen } from '@/screens/owner/MyCarsScreen';
import { CarFormScreen } from '@/screens/owner/CarFormScreen';
import { useAuthStore } from '@/store/authStore';

import { MainTabs } from './MainTabs';
import {
  clearPendingPushRoute,
  flushPendingPushRoute,
  navigationRef,
} from './navigationRef';
import type { RootStackParamList } from './types';

const Stack = createNativeStackNavigator<RootStackParamList>();

const navTheme: Theme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    background: palette.bg,
    card: palette.surface,
    text: palette.text,
    border: palette.border,
    primary: palette.primary,
  },
};

export function RootNavigator() {
  const status = useAuthStore((s) => s.status);
  const bootstrap = useAuthStore((s) => s.bootstrap);
  const bootstrapError = useAuthStore((s) => s.bootstrapError);

  if (status === 'loading') {
    return <Loading />;
  }

  // Offline/server xatosi — sessiya SAQLANGAN, faqat retry taklif qilamiz
  // (login ekraniga tushirish foydalanuvchini qayta SMS OTP'ga majburlardi).
  if (status === 'error') {
    return <ErrorView error={bootstrapError} onRetry={() => void bootstrap()} />;
  }

  const authed = status === 'authenticated';

  // Sovuq startda push bosilgan bo'lsa, intent navbatda turadi: navigator
  // tayyor bo'lgach — login qilingan bo'lsa bajaramiz, aks holda bekor qilamiz
  // (auth-himoyalangan ekranlarga kirib qolmaslik uchun).
  const onNavigationReady = () => {
    if (useAuthStore.getState().status === 'authenticated') {
      flushPendingPushRoute();
    } else {
      clearPendingPushRoute();
    }
  };

  return (
    <NavigationContainer ref={navigationRef} theme={navTheme} onReady={onNavigationReady}>
      <Stack.Navigator
        screenOptions={{
          headerStyle: { backgroundColor: palette.surface },
          headerTintColor: palette.text,
          headerTitleStyle: { color: palette.text },
          contentStyle: { backgroundColor: palette.bg },
          headerShadowVisible: false,
        }}
      >
        {authed ? (
          <>
            <Stack.Screen name="Main" component={MainTabs} options={{ headerShown: false }} />
            <Stack.Screen
              name="CarDetail"
              component={CarDetailScreen}
              options={{ title: '' , headerTransparent: true }}
            />
            <Stack.Screen
              name="CreateBooking"
              component={CreateBookingScreen}
              options={{ title: t.booking.createTitle }}
            />
            <Stack.Screen
              name="BookingDetail"
              component={BookingDetailScreen}
              options={{ title: t.tabs.bookings }}
            />
            <Stack.Screen
              name="ChatRoom"
              component={ChatScreen}
              options={{ title: t.chat.title }}
            />
            <Stack.Screen name="Kyc" component={KycScreen} options={{ title: t.kyc.title }} />
            <Stack.Screen
              name="MyCars"
              component={MyCarsScreen}
              options={{ title: t.owner.myCars }}
            />
            <Stack.Screen
              name="CarForm"
              component={CarFormScreen}
              options={{ title: t.owner.addCar }}
            />
            <Stack.Screen
              name="Payouts"
              component={PayoutsScreen}
              options={{ title: t.payouts.title }}
            />
          </>
        ) : (
          <>
            <Stack.Screen name="Phone" component={PhoneScreen} options={{ headerShown: false }} />
            <Stack.Screen name="Otp" component={OtpScreen} options={{ title: '' }} />
          </>
        )}
      </Stack.Navigator>
    </NavigationContainer>
  );
}
