import { useEffect } from "react";
import { ActivityIndicator, StyleSheet, Text, View } from "react-native";
import { Stack, usePathname, useRouter } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { SmartBioEmblem } from "../src/components/SmartBioMotif";
import { AuthProvider, useAuth } from "../src/context/AuthContext";
import { palette } from "../src/theme/tokens";
import { LanguageProvider, useLanguage } from "../src/i18n/LanguageContext";

function AuthNavigatorGate() {
  const { initializing, session } = useAuth();
  const { t } = useLanguage();
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    if (initializing) return;

    const inAuthGroup = pathname.startsWith("/auth");
    const isAuthCallback = pathname === "/auth/callback";

    if (!session && !inAuthGroup) {
      router.replace("/auth");
    } else if (session && inAuthGroup && !isAuthCallback) {
      router.replace("/(tabs)");
    }
  }, [initializing, pathname, router, session]);

  if (initializing) {
    return (
      <View style={styles.splash}>
        <SmartBioEmblem size={44} />
        <ActivityIndicator size="small" color={palette.teal} />
        <Text style={styles.splashText}>{t("Opening your SMARTBIO workspace…")}</Text>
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
      <LanguageProvider>
        <AuthProvider>
          <StatusBar style="light" />
          <AuthNavigatorGate />
        </AuthProvider>
      </LanguageProvider>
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
