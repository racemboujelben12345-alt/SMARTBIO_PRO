import { Tabs } from "expo-router";
import { Activity, Camera, FlaskConical, ShieldCheck, UserRound } from "lucide-react-native";
import { palette } from "../../src/theme/tokens";

const items = [
  { name: "index", title: "Home", Icon: Activity },
  { name: "capture", title: "Capture", Icon: Camera },
  { name: "research", title: "Research", Icon: FlaskConical },
  { name: "quality", title: "Quality", Icon: ShieldCheck },
  { name: "profile", title: "Profile", Icon: UserRound },
] as const;

export default function TabLayout() {
  return (
    <Tabs screenOptions={{
      headerShown: false,
      tabBarActiveTintColor: palette.teal,
      tabBarInactiveTintColor: palette.muted,
      tabBarStyle: { backgroundColor: "#091A28", borderTopColor: palette.border, height: 76, paddingTop: 10, paddingBottom: 14 },
      tabBarLabelStyle: { fontSize: 10, fontWeight: "600" },
    }}>
      {items.map(({ name, title, Icon }) => (
        <Tabs.Screen key={name} name={name} options={{
          title,
          tabBarIcon: ({ color, size }) => <Icon color={color} size={size} strokeWidth={2.1} />,
        }} />
      ))}
    </Tabs>
  );
}
