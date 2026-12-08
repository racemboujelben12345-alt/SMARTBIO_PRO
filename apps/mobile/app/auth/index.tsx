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
import {
  validateAuthForm,
  validateEmailInput,
} from "../../src/lib/authValidation";
import { palette, radii, typography } from "../../src/theme/tokens";
import { useLanguage } from "../../src/i18n/LanguageContext";

type AuthMode = "signin" | "signup";

export default function AuthScreen() {
  const { t, language, setLanguage } = useLanguage();
  const {
    isConfigured,
    signInWithEmail,
    signUpWithEmail,
    requestPasswordReset,
    signInWithGoogle,
  } = useAuth();

  const [mode, setMode] = useState<AuthMode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [organization, setOrganization] = useState("");
  const [role, setRole] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [googleSubmitting, setGoogleSubmitting] = useState(false);
  const [resettingPassword, setResettingPassword] = useState(false);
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

    const validationError = validateAuthForm({
      mode,
      email,
      password,
      fullName,
    });
    if (validationError) {
      setErrorMessage(validationError);
      return;
    }

    setSubmitting(true);
    try {
      if (mode === "signin") {
        await signInWithEmail(email.trim(), password);
      } else {
        const result = await signUpWithEmail({
          email: email.trim(),
          password,
          fullName: fullName.trim(),
          organization: organization.trim(),
          role: role.trim(),
        });
        if (result.needsEmailConfirmation) {
          setSuccessMessage(
            t("Your account is created. Please open the confirmation link sent to your email before signing in."),
          );
          setMode("signin");
        } else {
          setSuccessMessage(t("Your account is ready."));
        }
      }
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? t(error.message)
          : t("Unable to complete sign-in. Please try again."),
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
          ? t(error.message)
          : t("Google sign-in could not be completed."),
      );
    } finally {
      setGoogleSubmitting(false);
    }
  };

  const handlePasswordReset = async () => {
    setErrorMessage(null);
    setSuccessMessage(null);

    const emailError = validateEmailInput(email);
    if (emailError) {
      setErrorMessage(
        t("Enter your account email above first, then choose Forgot password."),
      );
      return;
    }

    setResettingPassword(true);
    try {
      await requestPasswordReset(email.trim());
      setSuccessMessage(
        t("If an account exists for that email, a password reset link has been sent."),
      );
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? t(error.message)
          : t("Could not send password reset email."),
      );
    } finally {
      setResettingPassword(false);
    }
  };

  const anyBusy = submitting || googleSubmitting || resettingPassword;

  return (
    <ScreenShell keyboardAware maxWidth={500}>
      <View style={styles.headerBlock}>
        <View style={styles.languagePicker}>
          {([{ value: "fr", label: "Français" }, { value: "en", label: "English" }] as const).map((item) => (
            <Pressable key={item.value} accessibilityRole="button" accessibilityState={{ selected: language === item.value }} onPress={() => setLanguage(item.value)} style={[styles.languageChoice, language === item.value && styles.languageChoiceActive]}>
              <Text style={[styles.languageChoiceText, language === item.value && styles.languageChoiceTextActive]}>{item.label}</Text>
            </Pressable>
          ))}
        </View>
        <View style={styles.brandRow}>
          <SmartBioEmblem size={44} />
          <View>
            <Text style={styles.brand}>{t("SMARTBIO PRO")}</Text>
            <Text style={styles.brandSub}>
              {t("Optical biomarker research companion")}
            </Text>
          </View>
        </View>

        <OpticalHorizonMotif tone="onDark" />

        <View style={styles.welcomeCopy}>
          <Text style={styles.heroTitle}>
            {mode === "signin"
              ? t("Thoughtful research, built around human care.")
              : t("Create your researcher account.")}
          </Text>
          <Text style={styles.heroSubtitle}>
            {mode === "signin"
              ? t("Sign in to document guided acquisitions, review your study notes, and check local research records.")
              : t("Set up a private workspace for Hemoglobin and Bilirubin research documentation.")}
          </Text>
        </View>
      </View>

      <Panel style={styles.card}>
        {!isConfigured ? (
          <StatusBanner
            tone="warning"
            title={t("Supabase setup required")}
            message={t("Set EXPO_PUBLIC_SUPABASE_URL and EXPO_PUBLIC_SUPABASE_ANON_KEY in apps/mobile/.env to activate sign-in, registration, and Google OAuth.")}
          />
        ) : null}

        {errorMessage ? (
          <StatusBanner
            tone="error"
            title={t("Unable to continue")}
            message={t(errorMessage)}
          />
        ) : null}

        {successMessage ? (
          <StatusBanner
            tone="success"
            title={mode === "signin" ? t("Check your inbox") : t("Account ready")}
            message={t(successMessage)}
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
              {t("Sign in")}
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
              {t("Create account")}
            </Text>
          </Pressable>
        </View>

        <ActionButton
          label={t("Continue with Google")}
          variant="secondary"
          loading={googleSubmitting}
          disabled={anyBusy}
          onPress={handleGoogleSignIn}
        />

        <View style={styles.dividerRow}>
          <View style={styles.dividerLine} />
          <Text style={styles.dividerText}>{t("or continue with email")}</Text>
          <View style={styles.dividerLine} />
        </View>

        {mode === "signup" ? (
          <>
            <FormField
              label={t("Full name")}
              placeholder={t("Dr. Amina Benali")}
              value={fullName}
              onChangeText={setFullName}
              autoCapitalize="words"
              textContentType="name"
            />
            <View style={styles.optionalGrid}>
              <View style={styles.optionalCol}>
                <FormField
                  label={t("Organization (optional)")}
                  placeholder={t("University clinic or lab")}
                  value={organization}
                  onChangeText={setOrganization}
                />
              </View>
              <View style={styles.optionalCol}>
                <FormField
                  label={t("Role (optional)")}
                  placeholder={t("Researcher or coordinator")}
                  value={role}
                  onChangeText={setRole}
                />
              </View>
            </View>
          </>
        ) : null}

        <FormField
          label={t("Email address")}
          placeholder={t("name@institution.org")}
          value={email}
          onChangeText={setEmail}
          keyboardType="email-address"
          autoCapitalize="none"
          autoCorrect={false}
          textContentType="emailAddress"
          rightSlot={
            <View style={styles.iconSlot}>
              <Mail color={palette.subtle} size={17} />
            </View>
          }
        />

        <FormField
          label={t("Password")}
          placeholder={t("At least 8 characters")}
          value={password}
          onChangeText={setPassword}
          secureTextEntry={!showPassword}
          autoCapitalize="none"
          autoCorrect={false}
          returnKeyType="done"
          onSubmitEditing={handleSubmit}
          textContentType={mode === "signin" ? "password" : "newPassword"}
          rightSlot={
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={
                showPassword ? t("Hide password") : t("Show password")
              }
              accessibilityState={{ selected: showPassword }}
              onPress={() => setShowPassword((prev) => !prev)}
              hitSlop={8}
              style={({ pressed }) => [
                styles.eyeButton,
                pressed && styles.pressed,
              ]}
            >
              {showPassword ? (
                <EyeOff color={palette.teal} size={18} />
              ) : (
                <Eye color={palette.muted} size={18} />
              )}
            </Pressable>
          }
        />

        {mode === "signin" ? (
          <View style={styles.helperLinksRow}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={t("Forgot password")}
              disabled={anyBusy}
              onPress={handlePasswordReset}
              style={({ pressed }) => [styles.inlineLinkBtn, pressed && styles.pressed]}
            >
              <Text style={styles.inlineLinkText}>
                {resettingPassword ? t("Sending reset email…") : t("Forgot password?")}
              </Text>
            </Pressable>
          </View>
        ) : null}

        <ActionButton
          label={mode === "signin" ? t("Sign in") : t("Create account")}
          loading={submitting}
          disabled={anyBusy}
          onPress={handleSubmit}
          icon={<LockKeyhole color={palette.tealText} size={16} />}
        />

        <View style={styles.switchFooter}>
          <Text style={styles.switchPrompt}>
            {mode === "signin"
              ? t("New to SMARTBIO PRO?")
              : t("Already have an account?")}
          </Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => switchMode(mode === "signin" ? "signup" : "signin")}
            style={({ pressed }) => [styles.inlineLinkBtn, pressed && styles.pressed]}
          >
            <Text style={styles.inlineLinkText}>
              {mode === "signin" ? t("Create an account") : t("Sign in")}
            </Text>
          </Pressable>
        </View>
      </Panel>

      <Text style={styles.reassurance}>
        {t("SMARTBIO PRO is a non-diagnostic research companion. Any photo you capture remains privately on your device and is never uploaded.")}
      </Text>
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
  languagePicker: { flexDirection: "row", justifyContent: "flex-end", gap: 8 },
  languageChoice: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 10, borderWidth: 1, borderColor: palette.border, backgroundColor: palette.surface },
  languageChoiceActive: { backgroundColor: palette.tealSoft, borderColor: palette.teal },
  languageChoiceText: { color: palette.muted, fontSize: 12, fontWeight: "600" },
  languageChoiceTextActive: { color: palette.teal, fontWeight: "700" },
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
  iconSlot: {
    width: 36,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
  },
  eyeButton: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
  },
  helperLinksRow: {
    flexDirection: "row",
    justifyContent: "flex-end",
    marginTop: -6,
  },
  switchFooter: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingTop: 2,
  },
  switchPrompt: {
    color: palette.muted,
    fontSize: 13,
  },
  inlineLinkBtn: {
    paddingVertical: 4,
    paddingHorizontal: 2,
  },
  inlineLinkText: {
    color: palette.teal,
    fontSize: 13,
    fontWeight: "700",
  },
  pressed: {
    opacity: 0.72,
  },
  reassurance: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
    textAlign: "center",
    paddingHorizontal: 12,
  },
});
