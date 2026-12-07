import { useCallback, useEffect, useState } from "react";
import { Pressable, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import { useRouter } from "expo-router";
import { ArrowRight, RefreshCw } from "lucide-react-native";
import { ScreenShell } from "../../src/components/ScreenShell";
import {
  OpticalHorizonMotif,
  SmartBioEmblem,
} from "../../src/components/SmartBioMotif";
import {
  Eyebrow,
  HairlineDivider,
  Panel,
  SectionTitle,
  StatusBanner,
  StatusPill,
} from "../../src/components/UiPrimitives";
import { useAuth } from "../../src/context/AuthContext";
import { getResearchOverview, type ResearchOverview } from "../../src/lib/api";
import { listResearchSessions } from "../../src/lib/researchData";
import { palette, radii, typography } from "../../src/theme/tokens";
import { useLanguage } from "../../src/i18n/LanguageContext";

function getInitials(name: string, email: string): string {
  const source = name.trim() || email.trim();
  if (!source) return "SB";
  const parts = source.split(/[\s@._-]+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export default function HomeScreen() {
  const { t } = useLanguage();
  const { width } = useWindowDimensions();
  const router = useRouter();
  const { session, user, profile } = useAuth();

  const [overview, setOverview] = useState<ResearchOverview | null>(null);
  const [sessionCount, setSessionCount] = useState<number | null>(null);
  const [apiState, setApiState] = useState<"loading" | "online" | "offline">(
    "loading",
  );
  const [refreshing, setRefreshing] = useState(false);

  const loadDashboard = useCallback(async () => {
    setApiState("loading");

    const apiPromise = session?.access_token
      ? getResearchOverview(session.access_token)
      : Promise.reject(new Error("Missing session token"));

    const sessionsPromise = user?.id
      ? listResearchSessions(user.id, 50)
      : Promise.resolve([]);

    const [apiResult, sessionsResult] = await Promise.allSettled([
      apiPromise,
      sessionsPromise,
    ]);

    if (apiResult.status === "fulfilled") {
      setOverview(apiResult.value);
      setApiState("online");
    } else {
      setOverview(null);
      setApiState("offline");
    }

    if (sessionsResult.status === "fulfilled") {
      setSessionCount(sessionsResult.value.length);
    }
  }, [session?.access_token, user?.id]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const onRefresh = async () => {
    setRefreshing(true);
    try {
      await loadDashboard();
    } finally {
      setRefreshing(false);
    }
  };

  const wide = width >= 680;
  const displayName =
    profile?.fullName?.trim() || user?.email?.split("@")[0] || t("Researcher");
  const initials = getInitials(profile?.fullName ?? "", user?.email ?? "");

  return (
    <ScreenShell refreshing={refreshing} onRefresh={onRefresh}>
      <View style={styles.topbar}>
        <View style={styles.brandRow}>
          <SmartBioEmblem size={38} />
          <View>
            <Text style={styles.brand}>{t("SMARTBIO")}</Text>
            <Text style={styles.brandSub}>{t("Optical Biomarker Research")}</Text>
          </View>
        </View>

        <Pressable
          accessibilityRole="button"
          accessibilityLabel={t("Open your researcher profile")}
          onPress={() => router.push("/(tabs)/profile")}
          style={({ pressed }) => [styles.avatar, pressed && styles.pressed]}
        >
          <Text style={styles.avatarText}>{initials}</Text>
        </Pressable>
      </View>

      <View style={styles.welcomeCard}>
        <Text style={styles.welcomeEyebrow}>Welcome, {displayName}</Text>
        <Text style={styles.heroTitle}>
          {t("Careful smartphone capture for trustworthy biomarker science.")}
        </Text>
        <Text style={styles.heroCopy}>
          {t("Document acquisitions calmly under clear conditions while keeping raw images private on your device.")}
        </Text>

        <OpticalHorizonMotif tone="onDark" />

        <View style={styles.heroFacts}>
          <View style={styles.heroFact}>
            <Text style={styles.heroFactLabel}>{t("STUDY BRANCHES")}</Text>
            <Text style={styles.heroFactValue}>{t("Hemoglobin and Bilirubin")}</Text>
          </View>
          <View style={styles.heroFact}>
            <Text style={styles.heroFactLabel}>{t("INTENDED USE")}</Text>
            <Text style={styles.heroFactValue}>{t("Non-diagnostic research")}</Text>
          </View>
        </View>
      </View>

      <View style={styles.sectionHeader}>
        <SectionTitle
          subtitle={t("A quiet overview of your recorded sessions and local research workspace.")}
        >
          {t("Workspace summary")}
        </SectionTitle>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={t("Refresh workspace status")}
          onPress={loadDashboard}
          style={({ pressed }) => [styles.refreshChip, pressed && styles.pressed]}
        >
          <View
            style={[
              styles.statusDot,
              {
                backgroundColor:
                  apiState === "online"
                    ? palette.teal
                    : apiState === "offline"
                      ? palette.terracotta
                      : palette.amber,
              },
            ]}
          />
          <Text style={styles.refreshChipText}>
            {apiState === "online"
              ? t("Local API connected")
              : apiState === "offline"
                ? t("Local API offline")
                : t("Checking API")}
          </Text>
          <RefreshCw color={palette.muted} size={13} />
        </Pressable>
      </View>

      <Panel style={styles.summaryPanel}>
        <View style={[styles.summaryGrid, wide && styles.summaryGridWide]}>
          <View style={styles.summaryCell}>
            <Eyebrow>{t("Recorded captures")}</Eyebrow>
            <Text style={styles.summaryValue}>
              {sessionCount === null ? "—" : sessionCount}
            </Text>
            <Text style={styles.summaryHint}>
              {t("Saved privately to your research log")}
            </Text>
          </View>

          {wide ? (
            <View style={styles.verticalRule} />
          ) : (
            <HairlineDivider />
          )}

          <View style={styles.summaryCell}>
            <Eyebrow>{t("Local report files")}</Eyebrow>
            <Text style={styles.summaryValue}>
              {overview ? overview.artifactCount : "—"}
            </Text>
            <Text style={styles.summaryHint}>
              {overview
                ? t("Detected in local Python outputs")
                : t("Available when local API is running")}
            </Text>
          </View>

          {wide ? (
            <View style={styles.verticalRule} />
          ) : (
            <HairlineDivider />
          )}

          <View style={styles.summaryCell}>
            <Eyebrow>{t("Automated reading")}</Eyebrow>
            <View style={styles.summaryPillWrap}>
              <StatusPill label={t("Not available yet")} tone="amber" />
            </View>
            <Text style={styles.summaryHint}>
              {t("No clinical estimate is generated here")}
            </Text>
          </View>
        </View>
      </Panel>

      {apiState === "offline" ? (
        <StatusBanner
          tone="info"
          title={t("Working offline from the local research server")}
          message={t("You can still capture photos locally and save session details. Start the Node.js API whenever you want to inspect local Python output files.")}
          actionLabel={t("Try connecting again")}
          onAction={loadDashboard}
        />
      ) : null}

      <SectionTitle subtitle={t("Choose where you would like to begin.")}>
        {t("Workflows")}
      </SectionTitle>

      <Panel style={styles.workflowPanel}>
        <Pressable
          accessibilityRole="button"
          onPress={() => router.push("/(tabs)/capture")}
          style={({ pressed }) => [styles.workflowRow, pressed && styles.pressed]}
        >
          <View style={styles.workflowCopy}>
            <View style={styles.workflowTitleRow}>
              <Text style={styles.workflowTitle}>{t("Start a guided capture")}</Text>
              <StatusPill label={t("3 simple steps")} tone="teal" />
            </View>
            <Text style={styles.workflowDescription}>
              {t("Choose the study area, note the lighting, and take a local photo that remains on this device.")}
            </Text>
          </View>
          <ArrowRight color={palette.teal} size={18} />
        </Pressable>

        <HairlineDivider />

        <Pressable
          accessibilityRole="button"
          onPress={() => router.push("/(tabs)/research")}
          style={({ pressed }) => [styles.workflowRow, pressed && styles.pressed]}
        >
          <View style={styles.workflowCopy}>
            <View style={styles.workflowTitleRow}>
              <Text style={styles.workflowTitle}>{t("Review research and results")}</Text>
              <StatusPill label={t("Transparency")} tone="sage" />
            </View>
            <Text style={styles.workflowDescription}>
              {t("View your recorded sessions, check what analysis steps are pending, and inspect local Python file counts.")}
            </Text>
          </View>
          <ArrowRight color={palette.teal} size={18} />
        </Pressable>
      </Panel>

      <View style={styles.boundaryFooter}>
        <Text style={styles.boundaryText}>
          {t("SMARTBIO PRO is a research prototype for exploring smartphone optical signals. It is not a medical device and does not replace laboratory Hemoglobin or Bilirubin testing.")}
        </Text>
      </View>
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
  topbar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  brandRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 11,
  },
  brand: {
    color: palette.text,
    fontSize: 15,
    fontWeight: "800",
    letterSpacing: 1.5,
  },
  brandSub: {
    color: palette.muted,
    fontSize: 12,
    marginTop: 1,
  },
  avatar: {
    width: 42,
    height: 42,
    borderRadius: 13,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: {
    color: palette.teal,
    fontWeight: "700",
    fontSize: 13,
  },
  welcomeCard: {
    backgroundColor: palette.teal,
    borderRadius: radii.card,
    padding: 24,
    gap: 14,
  },
  welcomeEyebrow: {
    color: "#B8DCD8",
    fontSize: 13,
    fontWeight: "600",
  },
  heroTitle: {
    color: palette.tealText,
    fontFamily: typography.serif,
    fontSize: 27,
    lineHeight: 34,
    fontWeight: "600",
    letterSpacing: -0.2,
  },
  heroCopy: {
    color: "#DCEAE8",
    fontSize: 14,
    lineHeight: 21,
    maxWidth: 520,
  },
  heroFacts: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 24,
    paddingTop: 2,
  },
  heroFact: {
    gap: 3,
  },
  heroFactLabel: {
    color: "#A7CBC7",
    fontSize: 10,
    fontWeight: "700",
    letterSpacing: 1.1,
  },
  heroFactValue: {
    color: palette.tealText,
    fontSize: 13,
    fontWeight: "600",
  },
  sectionHeader: {
    flexDirection: "row",
    alignItems: "flex-end",
    justifyContent: "space-between",
    gap: 12,
    flexWrap: "wrap",
  },
  refreshChip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 7,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radii.pill,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  statusDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
  },
  refreshChipText: {
    color: palette.muted,
    fontSize: 12,
    fontWeight: "600",
  },
  summaryPanel: {
    padding: 20,
  },
  summaryGrid: {
    gap: 16,
  },
  summaryGridWide: {
    flexDirection: "row",
    alignItems: "stretch",
    gap: 0,
  },
  summaryCell: {
    flex: 1,
    gap: 6,
    paddingHorizontal: 4,
  },
  verticalRule: {
    width: 1,
    backgroundColor: palette.border,
    marginHorizontal: 18,
  },
  summaryValue: {
    color: palette.text,
    fontFamily: typography.serif,
    fontSize: 28,
    fontWeight: "600",
    marginTop: 2,
  },
  summaryPillWrap: {
    marginTop: 6,
    marginBottom: 2,
  },
  summaryHint: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 17,
  },
  workflowPanel: {
    padding: 0,
    overflow: "hidden",
  },
  workflowRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 16,
    padding: 20,
  },
  workflowCopy: {
    flex: 1,
    gap: 6,
  },
  workflowTitleRow: {
    flexDirection: "row",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 8,
  },
  workflowTitle: {
    color: palette.text,
    fontSize: 16,
    fontWeight: "700",
  },
  workflowDescription: {
    color: palette.muted,
    fontSize: 13,
    lineHeight: 19,
  },
  pressed: {
    opacity: 0.78,
  },
  boundaryFooter: {
    paddingHorizontal: 8,
    paddingTop: 2,
  },
  boundaryText: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
    textAlign: "center",
  },
});
