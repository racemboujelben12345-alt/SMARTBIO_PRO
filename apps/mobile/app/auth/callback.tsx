import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Platform,
  StyleSheet,
  Text,
  View,
} from "react-native";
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
  const [callbackUrl, setCallbackUrl] = useState<string | null>(null);
  const [confirmationPending, setConfirmationPending] = useState(false);
  const [callbackInspected, setCallbackInspected] = useState(false);
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    if (initializing) return;

    let active = true;

    async function completeCallback() {
      try {
        const currentUrl =
          Platform.OS === "web" && typeof window !== "undefined"
            ? window.location.href
            : await Linking.getInitialURL();

        if (!currentUrl) return;

        const queryPart = currentUrl.includes("?")
          ? currentUrl.split("?")[1]?.split("#")[0] ?? ""
          : "";
        const queryParams = new URLSearchParams(queryPart);

        // Wait for explicit user confirmation before consuming TokenHash.
        if (queryParams.has("token_hash")) {
          if (active) {
            setCallbackUrl(currentUrl);
            setConfirmationPending(true);
          }
          return;
        }

        // An existing session does not need another callback exchange.
        if (!session) {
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
      } finally {
        if (active) setCallbackInspected(true);
      }
    }

    void completeCallback();
    return () => {
      active = false;
    };
  }, [handleAuthCallbackUrl, initializing]);

  useEffect(() => {
    if (
      !initializing &&
      callbackInspected &&
      session &&
      !confirmationPending &&
      !error
    ) {
      router.replace("/(tabs)");
    }
  }, [
    callbackInspected,
    confirmationPending,
    error,
    initializing,
    router,
    session,
  ]);

  async function confirmEmail() {
    if (!callbackUrl) return;

    setConfirming(true);
    setError(null);
    try {
      const completed = await handleAuthCallbackUrl(callbackUrl);
      if (!completed) {
        throw new Error("The confirmation link is incomplete.");
      }
      setConfirmationPending(false);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not confirm your email address.",
      );
    } finally {
      setConfirming(false);
    }
  }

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
      ) : confirmationPending ? (
        <View style={styles.box}>
          <SmartBioEmblem size={42} />
          <Text style={styles.text}>
            Press the button below to confirm your email address and finish
            creating your account.
          </Text>
          <ActionButton
            label="Confirm email address"
            onPress={() => void confirmEmail()}
            loading={confirming}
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
    textAlign: "center",
  },
});
