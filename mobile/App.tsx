import 'react-native-gesture-handler';

import { QueryClientProvider } from '@tanstack/react-query';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { usePushNotifications } from '@/features/notifications/usePushNotifications';
import { queryClient } from '@/lib/queryClient';
import { RootNavigator } from '@/navigation/RootNavigator';
import { useAuthStore } from '@/store/authStore';

export default function App() {
  const bootstrap = useAuthStore((s) => s.bootstrap);

  // Ilova ochilganda saqlangan JWT sessiyani tiklaymiz.
  useEffect(() => {
    void bootstrap();
  }, [bootstrap]);

  // Push tokenni sessiya bilan sinxron ushlaydi + bosilgan push'ni deep-link qiladi.
  usePushNotifications();

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <QueryClientProvider client={queryClient}>
          <StatusBar style="light" />
          <RootNavigator />
        </QueryClientProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}
