import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { Eye, EyeOff, LockKeyhole, Mail } from "lucide-react-native";
import { ScreenShell } from "../../src/components/ScreenShell";
import {
  OpticalHorizonMotif,
  SmartBioEmblem,
} from "../../src/components/SmartBioMotif";
import {
  ActionButton,
  FormField,
  Panel,
  StatusBanner,
} from "../../src/components/UiPrimitives";
import { useAuth } from "../../src/context/AuthContext";
import { palette, radii, typography } from "../../src/theme/tokens";

type AuthMode = "signin" | "signup";

export default function AuthScreen() {
  const { isConfigured, signInWithEmail, signUpWithEmail, signInWithGoogle } =
    useAuth();

  const [mode, setMode] = useState<AuthMode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [organization, setOrganization] = useState("");
  const [role, setRole] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [googleSubmitting, setGoogleSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const switchMode = (nextMode: AuthMode) => {
    setMode(nextMode);
    setErrorMessage(null);
    setSuccessMessage(null);
  };

  const handleSubmit = async () => {
    setErrorMessage(null);
    setSuccessMessage(null);

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !trimmedEmail.includes("@")) {
      setErrorMessage("Please enter a valid email address.");
      return;
    }
    if (password.length < 8) {
      setErrorMessage("Password must be at least 8 characters long.");
      return;
    }
    if (mode === "signup" && fullName.trim().length < 2) {
      setErrorMessage(
        "Please enter your full name so we can set up your profile.",
      );
      return;
    }

    setSubmitting(true);
    try {
      if (mode === "signin") {
        await signInWithEmail(trimmedEmail, password);
      } else {
        const result = await signUpWithEmail({
          email: trimmedEmail,
          password,
          fullName: fullName.trim(),
          organization: organization.trim(),
          role: role.trim(),
        });
        if (result.needsEmailConfirmation) {
          setSuccessMessage(
            "Your account is created. Please open the confirmation link sent to your email before signing in.",
          );
          setMode("signin");
        } else {
          setSuccessMessage("Your account is ready.");
        }
      }
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Unable to complete sign-in. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleGoogleSignIn = async () => {
    setErrorMessage(null);
    setSuccessMessage(null);
    setGoogleSubmitting(true);
    try {
      await signInWithGoogle();
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Google sign-in could not be completed.",
      );
    } finally {
      setGoogleSubmitting(false);
    }
  };

  return (
    <ScreenShell keyboardAware maxWidth={500}>
      <View style={styles.headerBlock}>
        <View style={styles.brandRow}>
          <SmartBioEmblem size={44} />
          <View>
            <Text style={styles.brand}>SMARTBIO PRO</Text>
            <Text style={styles.brandSub}>
              Optical biomarker research companion
            </Text>
          </View>
        </View>

        <OpticalHorizonMotif />

        <View style={styles.welcomeCopy}>
          <Text style={styles.heroTitle}>
            {mode === "signin"
              ? "Thoughtful research, built around human care."
              : "Create your researcher account."}
          </Text>
          <Text style={styles.heroSubtitle}>
            {mode === "signin"
              ? "Sign in to document guided acquisitions, review your study notes, and check local research records."
              : "Set up a private workspace for Hemoglobin and Bilirubin research documentation."}
          </Text>
        </View>
      </View>

      <Panel style={styles.card}>
        {!isConfigured ? (
          <StatusBanner
            tone="warning"
            title="Supabase connection needed"
            message="Add EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_ANON_KEY to apps/mobile/.env to enable sign-in and account registration."
          />
        ) : null}

        {errorMessage ? (
          <StatusBanner
            tone="error"
            title="Unable to continue"
            message={errorMessage}
          />
        ) : null}

        {successMessage ? (
          <StatusBanner
            tone="success"
            title="Account created"
            message={successMessage}
          />
        ) : null}

        <View style={styles.modeTabs} accessibilityRole="tablist">
          <Pressable
            accessibilityRole="tab"
            accessibilityState={{ selected: mode === "signin" }}
            onPress={() => switchMode("signin")}
            style={[styles.modeTab, mode === "signin" && styles.modeTabActive]}
          >
            <Text
              style={[
                styles.modeTabText,
                mode === "signin" && styles.modeTabTextActive,
              ]}
            >
              Sign in
            </Text>
          </Pressable>
          <Pressable
            accessibilityRole="tab"
            accessibilityState={{ selected: mode === "signup" }}
            onPress={() => switchMode("signup")}
            style={[styles.modeTab, mode === "signup" && styles.modeTabActive]}
          >
            <Text
              style={[
                styles.modeTabText,
                mode === "signup" && styles.modeTabTextActive,
              ]}
            >
              Create account
            </Text>
          </Pressable>
        </View>

        <ActionButton
          label="Continue with Google"
          variant="secondary"
          loading={googleSubmitting}
          disabled={!isConfigured || submitting}
          onPress={handleGoogleSignIn}
        />

        <View style={styles.dividerRow}>
          <View style={styles.dividerLine} />
          <Text style={styles.dividerText}>or continue with email</Text>
          <View style={styles.dividerLine} />
        </View>

        {mode === "signup" ? (
          <>
            <FormField
              label="Full name"
              placeholder="Dr. Amina Benali"
              value={fullName}
              onChangeText={setFullName}
              autoCapitalize="words"
              textContentType="name"
            />
            <View style={styles.optionalGrid}>
              <View style={styles.optionalCol}>
                <FormField
                  label="Organization (optional)"
                  placeholder="University clinic or lab"
                  value={organization}
                  onChangeText={setOrganization}
                />
              </View>
              <View style={styles.optionalCol}>
                <FormField
                  label="Role (optional)"
                  placeholder="Researcher or coordinator"
                  value={role}
                  onChangeText={setRole}
                />
              </View>
            </View>
          </>
        ) : null}

        <FormField
          label="Email address"
          placeholder="name@institution.org"
          value={email}
          onChangeText={setEmail}
          keyboardType="email-address"
          autoCapitalize="none"
          autoCorrect={false}
          textContentType="emailAddress"
          rightSlot={<Mail color={palette.subtle} size={17} />}
        />

        <FormField
          label="Password"
          placeholder="At least 8 characters"
          value={password}
          onChangeText={setPassword}
          secureTextEntry={!showPassword}
          autoCapitalize="none"
          textContentType={mode === "signin" ? "password" : "newPassword"}
          rightSlot={
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={
                showPassword ? "Hide password" : "Show password"
              }
              onPress={() => setShowPassword((prev) => !prev)}
              hitSlop={10}
            >
              {showPassword ? (
                <EyeOff color={palette.muted} size={18} />
              ) : (
                <Eye color={palette.muted} size={18} />
              )}
            </Pressable>
          }
        />

        <ActionButton
          label={mode === "signin" ? "Sign in" : "Create account"}
          loading={submitting}
          disabled={!isConfigured || googleSubmitting}
          onPress={handleSubmit}
          icon={<LockKeyhole color={palette.tealText} size={16} />}
        />
      </Panel>

      <Text style={styles.reassurance}>
        SMARTBIO PRO is a non-diagnostic research companion. Any photo you capture remains privately on your device and is never uploaded.
      </Text>
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
  headerBlock: {
    gap: 16,
    paddingTop: 6,
  },
  brandRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  brand: {
    color: palette.text,
    fontSize: 16,
    fontWeight: "800",
    letterSpacing: 1.5,
  },
  brandSub: {
    color: palette.muted,
    fontSize: 12,
    marginTop: 2,
  },
  welcomeCopy: {
    gap: 8,
  },
  heroTitle: {
    color: palette.text,
    fontFamily: typography.serif,
    fontSize: 28,
    lineHeight: 35,
    fontWeight: "600",
    letterSpacing: -0.3,
  },
  heroSubtitle: {
    color: palette.muted,
    fontSize: 14,
    lineHeight: 21,
  },
  card: {
    padding: 24,
    borderRadius: radii.card,
    gap: 16,
  },
  modeTabs: {
    flexDirection: "row",
    backgroundColor: palette.surfaceRaised,
    padding: 4,
    borderRadius: radii.input,
  },
  modeTab: {
    flex: 1,
    minHeight: 42,
    borderRadius: 9,
    alignItems: "center",
    justifyContent: "center",
  },
  modeTabActive: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
  },
  modeTabText: {
    color: palette.muted,
    fontSize: 13,
    fontWeight: "600",
  },
  modeTabTextActive: {
    color: palette.teal,
    fontWeight: "700",
  },
  dividerRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  dividerLine: {
    flex: 1,
    height: 1,
    backgroundColor: palette.border,
  },
  dividerText: {
    color: palette.subtle,
    fontSize: 12,
  },
  optionalGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  optionalCol: {
    flexGrow: 1,
    minWidth: 180,
  },
  reassurance: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
    textAlign: "center",
    paddingHorizontal: 12,
  },
});
