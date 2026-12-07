import { useEffect } from "react";
import { ActivityIndicator, StyleSheet, Text, View } from "react-native";
import { Stack, useRouter, useSegments } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { SmartBioEmblem } from "../src/components/SmartBioMotif";
import { AuthProvider, useAuth } from "../src/context/AuthContext";
import { palette } from "../src/theme/tokens";

function AuthNavigatorGate() {
  const { initializing, session } = useAuth();
  const segments = useSegments();
  const router = useRouter();

  useEffect(() => {
    if (initializing) return;

    const firstSegment = segments[0];
    const inAuthGroup = firstSegment === "auth";

    if (!session && !inAuthGroup) {
      router.replace("/auth");
    } else if (session && inAuthGroup) {
      router.replace("/(tabs)");
    }
  }, [initializing, router, segments, session]);

  if (initializing) {
    return (
      <View style={styles.splash}>
        <SmartBioEmblem size={44} />
        <ActivityIndicator size="small" color={palette.teal} />
        <Text style={styles.splashText}>Opening your SMARTBIO workspace…</Text>
      </View>
    );
  }

  return (
    <Stack
      screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: palette.background },
      }}
    />
  );
}

export default function RootLayout() {
  return (
    <SafeAreaProvider>
      <AuthProvider>
        <StatusBar style="dark" />
        <AuthNavigatorGate />
      </AuthProvider>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  splash: {
    flex: 1,
    backgroundColor: palette.background,
    alignItems: "center",
    justifyContent: "center",
    gap: 14,
  },
  splashText: {
    color: palette.muted,
    fontSize: 13,
    fontWeight: "600",
  },
});
