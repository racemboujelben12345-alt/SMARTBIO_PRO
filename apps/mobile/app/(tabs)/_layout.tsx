import { Tabs } from "expo-router";
import { BookOpenText, Camera, Home, UserRound } from "lucide-react-native";
import { Platform } from "react-native";
import { palette } from "../../src/theme/tokens";
import { useLanguage } from "../../src/i18n/LanguageContext";

const items = [
  { name: "index", title: "Home", Icon: Home },
  { name: "capture", title: "Capture", Icon: Camera },
  { name: "research", title: "Research", Icon: BookOpenText },
  { name: "profile", title: "Profile", Icon: UserRound },
] as const;

export default function TabLayout() {
  const { t } = useLanguage();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: palette.teal,
        tabBarInactiveTintColor: palette.subtle,
        tabBarStyle: {
          backgroundColor: palette.surface,
          borderTopColor: palette.border,
          borderTopWidth: 1,
          height: Platform.OS === "ios" ? 84 : 70,
          paddingTop: 8,
          paddingBottom: Platform.OS === "ios" ? 24 : 10,
        },
        tabBarLabelStyle: { fontSize: 11, fontWeight: "600" },
      }}
    >
      {items.map(({ name, title, Icon }) => (
        <Tabs.Screen
          key={name}
          name={name}
          options={{
            title: t(title),
            tabBarAccessibilityLabel: t(title),
            tabBarIcon: ({ color, size }) => <Icon color={color} size={size - 1} strokeWidth={1.9} />,
          }}
        />
      ))}
    </Tabs>
  );
}
