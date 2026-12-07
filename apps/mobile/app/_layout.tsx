import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { palette } from "../src/theme/tokens";

export default function RootLayout() {
  return (
    <>
      <StatusBar style="light" />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: palette.background } }} />
    </>
  );
}
