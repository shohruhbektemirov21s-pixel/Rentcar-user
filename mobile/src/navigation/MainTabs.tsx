import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { StyleSheet, Text } from 'react-native';

import { t } from '@/lib/i18n';
import { palette, typography } from '@/lib/theme';
import { BookingsScreen } from '@/screens/booking/BookingsScreen';
import { ChatRoomsScreen } from '@/screens/chat/ChatRoomsScreen';
import { HomeScreen } from '@/screens/home/HomeScreen';
import { ProfileScreen } from '@/screens/profile/ProfileScreen';

import type { MainTabsParamList } from './types';

const Tab = createBottomTabNavigator<MainTabsParamList>();

// Ikonka kutubxonasiga bog'lanib qolmaslik uchun oddiy emoji glyph.
const icons: Record<keyof MainTabsParamList, string> = {
  Home: '🚗',
  Bookings: '📄',
  Chat: '💬',
  Profile: '👤',
};

export function MainTabs() {
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarActiveTintColor: palette.primary,
        tabBarInactiveTintColor: palette.textFaint,
        tabBarStyle: styles.bar,
        tabBarLabelStyle: styles.label,
        tabBarIcon: ({ color }) => (
          <Text style={[styles.icon, { color }]}>{icons[route.name]}</Text>
        ),
      })}
    >
      <Tab.Screen name="Home" component={HomeScreen} options={{ title: t.tabs.home }} />
      <Tab.Screen name="Bookings" component={BookingsScreen} options={{ title: t.tabs.bookings }} />
      <Tab.Screen name="Chat" component={ChatRoomsScreen} options={{ title: t.tabs.chat }} />
      <Tab.Screen name="Profile" component={ProfileScreen} options={{ title: t.tabs.profile }} />
    </Tab.Navigator>
  );
}

const styles = StyleSheet.create({
  bar: {
    backgroundColor: palette.surface,
    borderTopColor: palette.border,
    height: 62,
    paddingBottom: 8,
    paddingTop: 6,
  },
  label: { ...typography.tiny },
  icon: { fontSize: 18 },
});
