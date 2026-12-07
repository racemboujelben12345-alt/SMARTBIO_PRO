import { useEffect, useState } from "react";
import { ActivityIndicator, Platform, StyleSheet, Text, View } from "react-native";
import * as Linking from "expo-linking";
import { useRouter } from "expo-router";
import { SmartBioEmblem } from "../../src/components/SmartBioMotif";
import { ActionButton, StatusBanner } from "../../src/components/UiPrimitives";
import { useAuth } from "../../src/context/AuthContext";
import { palette } from "../../src/theme/tokens";

export default function AuthCallbackScreen() {
  const router = useRouter();
  const { handleAuthCallbackUrl, initializing, session } = useAuth();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (initializing || session) return;

    let active = true;

    async function completeCallback() {
      try {
        const currentUrl =
          Platform.OS === "web" && typeof window !== "undefined"
            ? window.location.href
            : await Linking.getInitialURL();

        if (currentUrl) {
          await handleAuthCallbackUrl(currentUrl);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Could not complete sign-in redirect.",
          );
        }
      }
    }

    completeCallback();
    return () => {
      active = false;
    };
  }, [handleAuthCallbackUrl, initializing, session]);

  useEffect(() => {
    if (!initializing && session) {
      router.replace("/(tabs)");
    }
  }, [initializing, router, session]);

  return (
    <View style={styles.container}>
      {error ? (
        <View style={styles.box}>
          <SmartBioEmblem size={42} />
          <StatusBanner
            tone="error"
            title="Sign-in did not complete"
            message={error}
          />
          <ActionButton
            label="Return to sign in"
            onPress={() => router.replace("/auth")}
          />
        </View>
      ) : (
        <View style={styles.box}>
          <SmartBioEmblem size={42} />
          <ActivityIndicator size="small" color={palette.teal} />
          <Text style={styles.text}>Finishing your sign-in…</Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: palette.background,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
  },
  box: {
    width: "100%",
    maxWidth: 400,
    gap: 16,
    alignItems: "center",
  },
  text: {
    color: palette.muted,
    fontSize: 14,
    fontWeight: "600",
  },
});
