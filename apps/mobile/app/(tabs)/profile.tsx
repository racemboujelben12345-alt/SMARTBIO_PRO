import { useEffect, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { Eye, EyeOff, LockKeyhole, LogOut, ShieldCheck } from "lucide-react-native";
import { ScreenShell } from "../../src/components/ScreenShell";
import {
  ActionButton,
  Eyebrow,
  FormField,
  HairlineDivider,
  Panel,
  SectionTitle,
  StatusBanner,
  StatusPill,
} from "../../src/components/UiPrimitives";
import { useAuth } from "../../src/context/AuthContext";
import { palette, radii, typography } from "../../src/theme/tokens";
import { useLanguage, type AppLanguage } from "../../src/i18n/LanguageContext";

export default function ProfileScreen() {
  const { language, setLanguage, t } = useLanguage();
  const {
    user,
    profile,
    profileSyncWarning,
    authProvider,
    updateProfile,
    updatePassword,
    signOut,
  } = useAuth();

  const [fullName, setFullName] = useState(profile?.fullName ?? "");
  const [organization, setOrganization] = useState(profile?.organization ?? "");
  const [role, setRole] = useState(profile?.role ?? "");

  const [savingProfile, setSavingProfile] = useState(false);
  const [profileMessage, setProfileMessage] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [passwordMessage, setPasswordMessage] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);

  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [signOutError, setSignOutError] = useState<string | null>(null);

  useEffect(() => {
    setFullName(profile?.fullName ?? "");
    setOrganization(profile?.organization ?? "");
    setRole(profile?.role ?? "");
  }, [profile]);

  const handleSaveProfile = async () => {
    setProfileMessage(null);
    setProfileError(null);

    if (fullName.trim().length < 2) {
      setProfileError(t("Please enter your name (at least 2 characters)."));
      return;
    }

    setSavingProfile(true);
    try {
      await updateProfile({ fullName, organization, role });
      setProfileMessage(t("Your profile details have been saved."));
    } catch (error) {
      setProfileError(
        error instanceof Error ? error.message : t("Could not save profile."),
      );
    } finally {
      setSavingProfile(false);
    }
  };

  const handleUpdatePassword = async () => {
    setPasswordMessage(null);
    setPasswordError(null);

    if (newPassword.length < 8) {
      setPasswordError(t("Please choose a password with at least 8 characters."));
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError(t("The two passwords do not match."));
      return;
    }

    setSavingPassword(true);
    try {
      await updatePassword(newPassword);
      setNewPassword("");
      setConfirmPassword("");
      setPasswordMessage(t("Your password has been updated."));
    } catch (error) {
      setPasswordError(
        error instanceof Error ? error.message : t("Could not update password."),
      );
    } finally {
      setSavingPassword(false);
    }
  };

  const handleSignOut = async () => {
    setSignOutError(null);
    setSigningOut(true);
    try {
      await signOut();
    } catch (error) {
      setSignOutError(
        error instanceof Error ? error.message : t("Could not sign out."),
      );
      setSigningOut(false);
    }
  };

  const initials = (fullName.trim() || user?.email?.trim() || "SB")
    .slice(0, 2)
    .toUpperCase();

  return (
    <ScreenShell keyboardAware>
      <View style={styles.header}>
        <Eyebrow>{t("Account")}</Eyebrow>
        <Text style={styles.title}>{t("Profile & privacy")}</Text>
        <Text style={styles.subtitle}>
          {t("Manage your researcher information, sign-in security, and active session.")}
        </Text>
      </View>

      <Panel style={styles.section}>
        <SectionTitle subtitle={t("Choose the language used throughout the app.")}>{t("Language")}</SectionTitle>
        <View style={styles.languageRow}>
          {([{ value: "fr", label: "Français" }, { value: "en", label: "English" }] as const).map((item) => (
            <Pressable
              key={item.value}
              accessibilityRole="button"
              accessibilityState={{ selected: language === item.value }}
              onPress={() => setLanguage(item.value as AppLanguage)}
              style={[styles.languageOption, language === item.value && styles.languageOptionActive]}
            >
              <Text style={[styles.languageOptionText, language === item.value && styles.languageOptionTextActive]}>{item.label}</Text>
            </Pressable>
          ))}
        </View>
      </Panel>

      <Panel style={styles.identityCard}>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>{initials}</Text>
        </View>
        <View style={{ flex: 1, gap: 4 }}>
          <Text style={styles.identityName}>
            {profile?.fullName?.trim() || t("SMARTBIO Researcher")}
          </Text>
          <Text style={styles.identityEmail}>{user?.email || t("Signed in")}</Text>
          <View style={styles.badgeRow}>
            <StatusPill
              label={
                authProvider === "google" ? t("Google account") : t("Email sign-in")
              }
              tone="teal"
            />
            <StatusPill label={t("Session active")} tone="sage" />
          </View>
        </View>
      </Panel>

      {profileSyncWarning ? (
        <StatusBanner
          tone="warning"
          title={t("Database sync pending")}
          message={t(profileSyncWarning)}
        />
      ) : null}

      <Panel style={styles.section}>
        <SectionTitle subtitle={t("Optional organization and role details help keep team workspaces clear.")}>
          {t("Personal details")}
        </SectionTitle>

        <FormField
          label={t("Email address")}
          value={user?.email ?? ""}
          editable={false}
          helperText={t("Used to sign in to your SMARTBIO account.")}
          style={styles.readOnlyInput}
        />

        <FormField
          label={t("Full name")}
          placeholder={t("Your name")}
          value={fullName}
          onChangeText={setFullName}
          autoCapitalize="words"
        />

        <FormField
          label={t("Organization (optional)")}
          placeholder={t("Clinic, hospital, or university")}
          value={organization}
          onChangeText={setOrganization}
        />

        <FormField
          label={t("Role (optional)")}
          placeholder={t("e.g., Clinical Coordinator, Researcher")}
          value={role}
          onChangeText={setRole}
        />

        {profileError ? (
          <StatusBanner tone="error" message={t(profileError)} />
        ) : null}
        {profileMessage ? (
          <StatusBanner tone="success" message={profileMessage} />
        ) : null}

        <ActionButton
          label={t("Save changes")}
          loading={savingProfile}
          onPress={handleSaveProfile}
        />
      </Panel>

      <Panel style={styles.section}>
        <SectionTitle subtitle={t("Manage how you sign in and how your research records are protected.")}>
          {t("Security & data care")}
        </SectionTitle>

        {authProvider === "google" ? (
          <StatusBanner
            tone="info"
            title={t("Signed in with Google")}
            message={t("Your password and two-step verification are managed through your Google account.")}
          />
        ) : (
          <View style={styles.passwordGroup}>
            <FormField
              label={t("New password")}
              placeholder={t("At least 8 characters")}
              value={newPassword}
              onChangeText={setNewPassword}
              secureTextEntry={!showNewPassword}
              autoCapitalize="none"
              rightSlot={
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={
                    showNewPassword ? t("Hide new password") : t("Show new password")
                  }
                  onPress={() => setShowNewPassword((prev) => !prev)}
                  hitSlop={8}
                  style={styles.eyeButton}
                >
                  {showNewPassword ? (
                    <EyeOff color={palette.teal} size={18} />
                  ) : (
                    <Eye color={palette.muted} size={18} />
                  )}
                </Pressable>
              }
            />
            <FormField
              label={t("Confirm new password")}
              placeholder={t("Re-enter new password")}
              value={confirmPassword}
              onChangeText={setConfirmPassword}
              secureTextEntry={!showNewPassword}
              autoCapitalize="none"
            />
            {passwordError ? (
              <StatusBanner tone="error" message={t(passwordError)} />
            ) : null}
            {passwordMessage ? (
              <StatusBanner tone="success" message={passwordMessage} />
            ) : null}
            <ActionButton
              label={t("Update password")}
              variant="secondary"
              loading={savingPassword}
              onPress={handleUpdatePassword}
              icon={<LockKeyhole color={palette.teal} size={16} />}
            />
          </View>
        )}

        <HairlineDivider />

        <View style={styles.privacyBox}>
          <ShieldCheck color={palette.sage} size={18} />
          <View style={{ flex: 1, gap: 4 }}>
            <Text style={styles.privacyTitle}>{t("How your data is handled")}</Text>
            <Text style={styles.privacyText}>
              {t("Your profile is stored separately from capture records using Row Level Security. Photos taken in Capture remain on your device and are never uploaded.")}
            </Text>
          </View>
        </View>
      </Panel>

      <Panel style={styles.section}>
        <SectionTitle>{t("Sign out")}</SectionTitle>
        {signOutError ? (
          <StatusBanner tone="error" message={t(signOutError)} />
        ) : null}

        {confirmSignOut ? (
          <View style={styles.confirmBox}>
            <Text style={styles.confirmCopy}>
              {t("Sign out of SMARTBIO on this device?")}
            </Text>
            <View style={styles.confirmButtons}>
              <View style={{ flex: 1 }}>
                <ActionButton
                  label={t("Stay signed in")}
                  variant="secondary"
                  disabled={signingOut}
                  onPress={() => setConfirmSignOut(false)}
                />
              </View>
              <View style={{ flex: 1 }}>
                <ActionButton
                  label={t("Confirm sign out")}
                  variant="danger"
                  loading={signingOut}
                  onPress={handleSignOut}
                  icon={<LogOut color={palette.terracottaText} size={16} />}
                />
              </View>
            </View>
          </View>
        ) : (
          <ActionButton
            label={t("Sign out")}
            variant="danger"
            onPress={() => setConfirmSignOut(true)}
            icon={<LogOut color={palette.terracottaText} size={16} />}
          />
        )}
      </Panel>

      <Text style={styles.foot}>
        {t("SMARTBIO PRO · Research Prototype · Not for Clinical Diagnosis")}
      </Text>
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
  languageRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  languageOption: { paddingVertical: 10, paddingHorizontal: 16, borderRadius: 12, borderWidth: 1, borderColor: palette.border, backgroundColor: palette.surface },
  languageOptionActive: { backgroundColor: palette.tealSoft, borderColor: palette.teal },
  languageOptionText: { color: palette.muted, fontSize: 13, fontWeight: "600" },
  languageOptionTextActive: { color: palette.teal, fontWeight: "700" },
  header: {
    gap: 5,
  },
  title: {
    color: palette.text,
    fontFamily: typography.serif,
    fontSize: 28,
    fontWeight: "600",
    letterSpacing: -0.3,
  },
  subtitle: {
    color: palette.muted,
    fontSize: 13,
    lineHeight: 20,
  },
  identityCard: {
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
  },
  avatar: {
    width: 56,
    height: 56,
    borderRadius: 16,
    backgroundColor: palette.teal,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: {
    color: palette.tealText,
    fontSize: 18,
    fontWeight: "700",
  },
  identityName: {
    color: palette.text,
    fontFamily: typography.serif,
    fontSize: 19,
    fontWeight: "600",
  },
  identityEmail: {
    color: palette.muted,
    fontSize: 13,
  },
  badgeRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
    marginTop: 4,
  },
  section: {
    gap: 16,
  },
  readOnlyInput: {
    opacity: 0.72,
  },
  passwordGroup: {
    gap: 12,
  },
  eyeButton: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
  },
  privacyBox: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    padding: 14,
    borderRadius: radii.input,
    backgroundColor: palette.sageSoft,
  },
  privacyTitle: {
    color: palette.text,
    fontSize: 13,
    fontWeight: "700",
  },
  privacyText: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
  },
  confirmBox: {
    gap: 10,
  },
  confirmCopy: {
    color: palette.text,
    fontSize: 13,
    fontWeight: "600",
  },
  confirmButtons: {
    flexDirection: "row",
    gap: 10,
  },
  foot: {
    color: palette.subtle,
    fontSize: 11,
    textAlign: "center",
    marginTop: 4,
  },
});
