import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  useWindowDimensions,
} from "react-native";
import { useRouter } from "expo-router";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BookOpenText,
  Camera,
  CheckCircle2,
  Clock3,
  Database,
  FileText,
  FlaskConical,
  LayoutDashboard,
  RefreshCw,
  ShieldCheck,
  UserRound,
  Wifi,
  WifiOff,
} from "lucide-react-native";
import { ScreenShell } from "../../src/components/ScreenShell";
import { SmartBioEmblem } from "../../src/components/SmartBioMotif";
import {
  ActionButton,
  Panel,
  StatusBanner,
  StatusPill,
} from "../../src/components/UiPrimitives";
import { useAuth } from "../../src/context/AuthContext";
import {
  getPipelineStatus,
  getResearchOverview,
  type PipelineStatus,
  type ResearchOverview,
} from "../../src/lib/api";
import { listResearchSessions } from "../../src/lib/researchData";
import type { ResearchSession } from "../../src/lib/types";
import { palette, radii } from "../../src/theme/tokens";
import { useLanguage } from "../../src/i18n/LanguageContext";

const WORKSPACES = [
  { key: "command", label: "Command Center", Icon: LayoutDashboard },
  { key: "datasets", label: "Dataset Explorer", Icon: Database },
  { key: "images", label: "Image & ROI Studio", Icon: Camera },
  { key: "quality", label: "Quality & Provenance", Icon: ShieldCheck },
  { key: "experiments", label: "Experiment Observatory", Icon: FlaskConical },
  { key: "evidence", label: "Evidence & Reports", Icon: FileText },
] as const;

type WorkspaceKey = (typeof WORKSPACES)[number]["key"];
type ApiState = "loading" | "online" | "offline";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function formatDate(value: string, language: "fr" | "en"): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString(language === "fr" ? "fr-FR" : "en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function MetricCard({
  label,
  value,
  detail,
}: {
  label: string;
  value: string | number;
  detail: string;
}) {
  return (
    <View style={styles.metricCard}>
      <Text style={styles.metricLabel}>{label}</Text>
      <Text style={styles.metricValue}>{value}</Text>
      <Text style={styles.metricDetail}>{detail}</Text>
    </View>
  );
}

export default function HomeScreen() {
  const { t, language } = useLanguage();
  const { width } = useWindowDimensions();
  const router = useRouter();
  const { session, user, profile } = useAuth();

  const [activeWorkspace, setActiveWorkspace] =
    useState<WorkspaceKey>("command");
  const [overview, setOverview] = useState<ResearchOverview | null>(null);
  const [pipeline, setPipeline] = useState<PipelineStatus | null>(null);
  const [sessions, setSessions] = useState<ResearchSession[]>([]);
  const [apiState, setApiState] = useState<ApiState>("loading");
  const [refreshing, setRefreshing] = useState(false);
  const [artifactQuery, setArtifactQuery] = useState("");

  const wide = width >= 900;
  const currentWorkspace = WORKSPACES.find(
    (item) => item.key === activeWorkspace,
  ) ?? WORKSPACES[0];

  const loadWorkbench = useCallback(async () => {
    setApiState("loading");

    const token = session?.access_token;
    const overviewRequest = token
      ? getResearchOverview(token)
      : Promise.reject(new Error("Missing session token"));
    const pipelineRequest = token
      ? getPipelineStatus(token)
      : Promise.reject(new Error("Missing session token"));
    const sessionsRequest = user?.id
      ? listResearchSessions(user.id, 100)
      : Promise.resolve([]);

    const [overviewResult, pipelineResult, sessionsResult] =
      await Promise.allSettled([
        overviewRequest,
        pipelineRequest,
        sessionsRequest,
      ]);

    if (overviewResult.status === "fulfilled") {
      setOverview(overviewResult.value);
    } else {
      setOverview(null);
    }

    if (pipelineResult.status === "fulfilled") {
      setPipeline(pipelineResult.value);
    } else {
      setPipeline(null);
    }

    if (sessionsResult.status === "fulfilled") {
      setSessions(sessionsResult.value);
    } else {
      setSessions([]);
    }

    setApiState(
      overviewResult.status === "fulfilled" ||
        pipelineResult.status === "fulfilled"
        ? "online"
        : "offline",
    );
  }, [session?.access_token, user?.id]);

  useEffect(() => {
    void loadWorkbench();
  }, [loadWorkbench]);

  const onRefresh = async () => {
    setRefreshing(true);
    try {
      await loadWorkbench();
    } finally {
      setRefreshing(false);
    }
  };

  const artifacts = overview?.artifacts ?? [];
  const filteredArtifacts = useMemo(() => {
    const query = artifactQuery.trim().toLowerCase();
    if (!query) return artifacts;
    return artifacts.filter((item) =>
      (item.name + " " + item.extension).toLowerCase().includes(query),
    );
  }, [artifactQuery, artifacts]);

  const displayName =
    profile?.fullName?.trim() || user?.email?.split("@")[0] || t("Researcher");
  const initials = displayName
    .split(/[\s@._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("") || "SB";

  const apiStatusLabel =
    apiState === "online"
      ? t("Local API connected")
      : apiState === "offline"
        ? t("Local API offline")
        : t("Checking API");

  const renderCommandCenter = () => (
    <View style={styles.sectionStack}>
      <View style={styles.hero}>
        <View style={styles.heroTopline}>
          <Text style={styles.eyebrow}>
            {t("Biomedical optical biomarker research platform")}
          </Text>
          <StatusPill
            label={apiStatusLabel}
            tone={apiState === "online" ? "sage" : apiState === "offline" ? "amber" : "neutral"}
          />
        </View>
        <Text style={styles.heroTitle}>SMARTBIO PRO</Text>
        <Text style={styles.heroCopy}>
          {t("Traceable data · quality-gated optical analysis · reproducible experiments")}
        </Text>
        <View style={styles.heroFooter}>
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

      <View style={styles.sectionHeading}>
        <View style={styles.sectionHeadingText}>
          <Text style={styles.sectionTitle}>{t("Operational overview")}</Text>
          <Text style={styles.sectionSubtitle}>
            {t("A live summary of your local research workspace.")}
          </Text>
        </View>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={t("Refresh workspace")}
          onPress={onRefresh}
          style={({ pressed }) => [styles.refreshButton, pressed && styles.pressed]}
        >
          <RefreshCw size={15} color={palette.teal} />
          <Text style={styles.refreshText}>{t("Refresh")}</Text>
        </Pressable>
      </View>

      <View style={styles.metricGrid}>
        <MetricCard
          label={t("Recorded captures")}
          value={sessions.length}
          detail={t("Saved research records")}
        />
        <MetricCard
          label={t("Report files")}
          value={overview ? overview.artifactCount : "—"}
          detail={t("Local artifacts detected")}
        />
        <MetricCard
          label={t("Python capabilities")}
          value={
            pipeline
              ? pipeline.capabilities.filter(
                  (item) => item.status === "available_in_python",
                ).length
              : "—"
          }
          detail={t("Available in the research package")}
        />
      </View>

      {apiState === "offline" ? (
        <StatusBanner
          tone="warning"
          title={t("Local research server not connected")}
          message={t("Your account remains available. Start the local Node.js API to inspect artifact metadata and Python pipeline capabilities.")}
          actionLabel={t("Try again")}
          onAction={() => void loadWorkbench()}
        />
      ) : null}

      <Panel style={styles.contentPanel}>
        <Text style={styles.panelTitle}>{t("Research workflow")}</Text>
        <Text style={styles.panelSubtitle}>
          {t("Move between the six workspaces using the navigation menu.")}
        </Text>
        <View style={styles.workflowSteps}>
          {[
            t("Raw data & provenance"),
            t("Integrity & eligibility"),
            t("Patient-safe partitions"),
            t("ROI & optical features"),
            t("Frozen experiments"),
            t("Evidence & reporting"),
          ].map((label, index) => (
            <View style={styles.workflowStep} key={label}>
              <View style={styles.stepNumber}>
                <Text style={styles.stepNumberText}>
                  {String(index + 1).padStart(2, "0")}
                </Text>
              </View>
              <Text style={styles.workflowStepText}>{label}</Text>
            </View>
          ))}
        </View>
      </Panel>
    </View>
  );

  const renderDatasetExplorer = () => (
    <View style={styles.sectionStack}>
      <Panel style={styles.contentPanel}>
        <Text style={styles.panelTitle}>{t("Dataset Explorer")}</Text>
        <Text style={styles.panelSubtitle}>
          {t("Inspect the metadata of files reported by the local research API. Raw datasets and patient images are not sent to the app.")}
        </Text>
        <TextInput
          accessibilityLabel={t("Search artifact files")}
          value={artifactQuery}
          onChangeText={setArtifactQuery}
          placeholder={t("Search by file name or format")}
          placeholderTextColor={palette.subtle}
          style={styles.searchInput}
          autoCapitalize="none"
        />
        <View style={styles.inventoryHeader}>
          <Text style={styles.inventoryCount}>
            {filteredArtifacts.length} / {artifacts.length} {t("files")}
          </Text>
          <StatusPill
            label={overview?.status === "available" ? t("Available") : t("Local only")}
            tone={overview?.status === "available" ? "sage" : "neutral"}
          />
        </View>
        {filteredArtifacts.length ? (
          filteredArtifacts.map((item) => (
            <View style={styles.artifactRow} key={item.name}>
              <View style={styles.artifactIcon}>
                <FileText size={17} color={palette.teal} />
              </View>
              <View style={styles.artifactCopy}>
                <Text style={styles.artifactName} numberOfLines={1}>
                  {item.name}
                </Text>
                <Text style={styles.artifactMeta}>
                  {item.extension.toUpperCase()} · {formatBytes(item.sizeBytes)}
                </Text>
              </View>
              <Text style={styles.artifactDate}>
                {formatDate(item.updatedAt, language)}
              </Text>
            </View>
          ))
        ) : (
          <View style={styles.emptyState}>
            <Database color={palette.subtle} size={28} />
            <Text style={styles.emptyTitle}>
              {artifactQuery ? t("No matching files") : t("No local report files found")}
            </Text>
            <Text style={styles.emptyCopy}>
              {t("Run a research workflow locally, then refresh this inventory.")}
            </Text>
          </View>
        )}
      </Panel>
    </View>
  );

  const renderImageStudio = () => (
    <View style={styles.sectionStack}>
      <Panel style={styles.featurePanel}>
        <View style={styles.featureIcon}>
          <Camera color={palette.teal} size={23} />
        </View>
        <Text style={styles.panelTitle}>{t("Guided image acquisition")}</Text>
        <Text style={styles.panelSubtitle}>
          {t("Choose the biomarker branch, document the anatomical site and illumination, and save a research record.")}
        </Text>
        <View style={styles.featureTags}>
          <StatusPill label={t("Hemoglobin (Hb)")} tone="blue" />
          <StatusPill label={t("Bilirubin")} tone="sage" />
          <StatusPill label={t("Photo stays on device")} tone="neutral" />
        </View>
        <ActionButton
          label={t("Open guided capture")}
          onPress={() => router.push("/(tabs)/capture")}
          icon={<ArrowRight color={palette.tealText} size={17} />}
        />
      </Panel>
      <Panel style={styles.contentPanel}>
        <Text style={styles.panelTitle}>{t("Acquisition safeguards")}</Text>
        <Text style={styles.panelSubtitle}>
          {t("The current mobile workflow records session details and keeps the original photo on the device. Automated ROI detection and biomarker estimation are not enabled here.")}
        </Text>
        <View style={styles.infoRow}>
          <ShieldCheck color={palette.sage} size={18} />
          <Text style={styles.infoRowText}>{t("Local image storage")}</Text>
        </View>
        <View style={styles.infoRow}>
          <CheckCircle2 color={palette.sage} size={18} />
          <Text style={styles.infoRowText}>{t("Patient-linked research record")}</Text>
        </View>
        <View style={styles.infoRow}>
          <Clock3 color={palette.amber} size={18} />
          <Text style={styles.infoRowText}>{t("Quality review pending")}</Text>
        </View>
      </Panel>
    </View>
  );

  const renderQuality = () => (
    <View style={styles.sectionStack}>
      {!pipeline ? (
        <StatusBanner
          tone="warning"
          title={t("Quality metadata unavailable")}
          message={t("Connect the local research API to retrieve the current Python pipeline capabilities. No checks are assumed to have passed.")}
          actionLabel={t("Try again")}
          onAction={() => void loadWorkbench()}
        />
      ) : (
        <>
          <Panel style={styles.contentPanel}>
            <Text style={styles.panelTitle}>{t("Research safeguards")}</Text>
            <Text style={styles.panelSubtitle}>
              {pipeline.scientificEngine} · {t("Research prototype")}
            </Text>
            <View style={styles.capabilityList}>
              {pipeline.capabilities.map((item) => (
                <View style={styles.capabilityRow} key={item.id}>
                  <View style={styles.capabilityCopy}>
                    <Text style={styles.capabilityTitle}>{t(item.label)}</Text>
                    <Text style={styles.capabilityDetail}>{t(item.detail)}</Text>
                  </View>
                  <StatusPill
                    label={
                      item.status === "available_in_python"
                        ? t("Available in Python")
                        : item.status === "pending"
                          ? t("Pending")
                          : t("Unavailable")
                    }
                    tone={
                      item.status === "available_in_python"
                        ? "sage"
                        : item.status === "pending"
                          ? "amber"
                          : "terracotta"
                    }
                  />
                </View>
              ))}
            </View>
          </Panel>
          <View style={styles.metricGrid}>
            <MetricCard
              label={t("Clinical validation")}
              value={t("Not validated")}
              detail={t("Research use only")}
            />
            <MetricCard
              label={t("Supported branches")}
              value={pipeline.supportedBiomarkers.length}
              detail={t("Separate biomarker workflows")}
            />
          </View>
        </>
      )}
    </View>
  );

  const renderExperiments = () => (
    <View style={styles.sectionStack}>
      <Panel style={styles.contentPanel}>
        <View style={styles.experimentHeading}>
          <FlaskConical color={palette.teal} size={22} />
          <Text style={styles.panelTitle}>{t("Experiment Observatory")}</Text>
        </View>
        <StatusPill
          label={
            overview?.analysisAvailable
              ? t("Analysis endpoint available")
              : t("Automated analysis unavailable")
          }
          tone={overview?.analysisAvailable ? "sage" : "amber"}
        />
        <Text style={styles.panelSubtitle}>
          {overview?.message
            ? t(overview.message)
            : t("The mobile application does not generate biomarker estimates.")}
        </Text>
        <View style={styles.experimentFacts}>
          <View style={styles.experimentFact}>
            <Text style={styles.metricLabel}>{t("Scientific status")}</Text>
            <Text style={styles.factValue}>
              {overview?.scientificStatus ?? "—"}
            </Text>
          </View>
          <View style={styles.experimentFact}>
            <Text style={styles.metricLabel}>{t("Clinical status")}</Text>
            <Text style={styles.factValue}>
              {pipeline?.clinicalValidation
                ? t("Not validated")
                : "—"}
            </Text>
          </View>
        </View>
      </Panel>
      <StatusBanner
        tone="info"
        title={t("No fabricated metrics")}
        message={t("Only genuine experiment reports produced by the Python research package can be reviewed. This screen does not create sample AUC, accuracy, or patient predictions.")}
      />
    </View>
  );

  const renderEvidence = () => (
    <View style={styles.sectionStack}>
      <Panel style={styles.contentPanel}>
        <Text style={styles.panelTitle}>{t("Evidence & Reports")}</Text>
        <Text style={styles.panelSubtitle}>
          {t("A metadata-only inventory of locally generated research artifacts.")}
        </Text>
        <View style={styles.evidenceSummary}>
          <Text style={styles.evidenceCount}>
            {overview?.artifactCount ?? "—"}
          </Text>
          <View style={styles.evidenceSummaryCopy}>
            <Text style={styles.evidenceSummaryTitle}>{t("Local report files")}</Text>
            <Text style={styles.artifactMeta}>
              {(overview?.artifactTypes ?? []).join(" · ") || t("No report formats detected")}
            </Text>
          </View>
        </View>
        {artifacts.slice(0, 8).map((item) => (
          <View style={styles.artifactRow} key={item.name}>
            <View style={styles.artifactIcon}>
              <FileText color={palette.teal} size={17} />
            </View>
            <View style={styles.artifactCopy}>
              <Text style={styles.artifactName} numberOfLines={1}>
                {item.name}
              </Text>
              <Text style={styles.artifactMeta}>
                {item.extension.toUpperCase()} · {formatBytes(item.sizeBytes)}
              </Text>
            </View>
          </View>
        ))}
        {!artifacts.length ? (
          <Text style={styles.emptyCopy}>
            {t("No local report files found")}
          </Text>
        ) : null}
        <View style={styles.divider} />
        <ActionButton
          label={t("Open saved research records")}
          variant="secondary"
          onPress={() => router.push("/(tabs)/research")}
          icon={<BookOpenText color={palette.text} size={17} />}
        />
      </Panel>
      <Text style={styles.researchDisclaimer}>
        {t("SMARTBIO PRO is a research prototype, not a clinical diagnostic device.")}
      </Text>
    </View>
  );

  const workspaceContent = {
    command: renderCommandCenter(),
    datasets: renderDatasetExplorer(),
    images: renderImageStudio(),
    quality: renderQuality(),
    experiments: renderExperiments(),
    evidence: renderEvidence(),
  }[activeWorkspace];

  return (
    <ScreenShell refreshing={refreshing} onRefresh={onRefresh} maxWidth={1500}>
      <View style={[styles.layout, wide && styles.layoutWide]}>
        <View style={[styles.navigation, wide && styles.navigationWide]}>
          <View style={styles.brandBlock}>
            <SmartBioEmblem size={38} />
            <View style={styles.brandCopy}>
              <Text style={styles.brand}>SMARTBIO PRO</Text>
              <Text style={styles.brandSub}>{t("Research Workbench")}</Text>
            </View>
          </View>

          {wide ? (
            <Text style={styles.navCaption}>{t("WORKSPACES")}</Text>
          ) : null}

          {wide ? (
            <View style={styles.navItems}>
              {WORKSPACES.map(({ key, label, Icon }) => {
                const selected = activeWorkspace === key;
                return (
                  <Pressable
                    key={key}
                    accessibilityRole="button"
                    accessibilityState={{ selected }}
                    onPress={() => setActiveWorkspace(key)}
                    style={({ pressed }) => [
                      styles.navItem,
                      selected && styles.navItemActive,
                      pressed && styles.pressed,
                    ]}
                  >
                    <Icon
                      size={17}
                      color={selected ? palette.teal : palette.subtle}
                    />
                    <Text
                      style={[
                        styles.navItemText,
                        selected && styles.navItemTextActive,
                      ]}
                    >
                      {t(label)}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          ) : (
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.mobileNavItems}
            >
              {WORKSPACES.map(({ key, label, Icon }) => {
                const selected = activeWorkspace === key;
                return (
                  <Pressable
                    key={key}
                    accessibilityRole="button"
                    accessibilityState={{ selected }}
                    onPress={() => setActiveWorkspace(key)}
                    style={[
                      styles.mobileNavItem,
                      selected && styles.mobileNavItemActive,
                    ]}
                  >
                    <Icon
                      size={15}
                      color={selected ? palette.teal : palette.subtle}
                    />
                    <Text
                      style={[
                        styles.mobileNavText,
                        selected && styles.navItemTextActive,
                      ]}
                    >
                      {t(label)}
                    </Text>
                  </Pressable>
                );
              })}
            </ScrollView>
          )}

          {wide ? (
            <Pressable
              accessibilityRole="button"
              onPress={() => router.push("/(tabs)/profile")}
              style={({ pressed }) => [styles.sidebarProfile, pressed && styles.pressed]}
            >
              <View style={styles.avatar}>
                <Text style={styles.avatarText}>{initials}</Text>
              </View>
              <View style={styles.profileCopy}>
                <Text numberOfLines={1} style={styles.profileName}>
                  {displayName}
                </Text>
                <Text style={styles.profileHint}>{t("Researcher account")}</Text>
              </View>
              <ArrowUpRight size={15} color={palette.subtle} />
            </Pressable>
          ) : null}
        </View>

        <View style={styles.mainContent}>
          <View style={styles.topbar}>
            <View style={styles.topbarCopy}>
              <Text style={styles.topbarEyebrow}>SMARTBIO / PRO</Text>
              <Text style={styles.topbarTitle}>{t(currentWorkspace.label)}</Text>
            </View>
            <View style={styles.topbarActions}>
              <View style={styles.connectionIndicator}>
                {apiState === "online" ? (
                  <Wifi color={palette.sage} size={15} />
                ) : apiState === "offline" ? (
                  <WifiOff color={palette.amber} size={15} />
                ) : (
                  <Activity color={palette.amber} size={15} />
                )}
                <Text style={styles.connectionText}>{apiStatusLabel}</Text>
              </View>
              {!wide ? (
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={t("Open profile")}
                  onPress={() => router.push("/(tabs)/profile")}
                  style={({ pressed }) => [styles.avatar, pressed && styles.pressed]}
                >
                  <Text style={styles.avatarText}>{initials}</Text>
                </Pressable>
              ) : null}
            </View>
          </View>
          {workspaceContent}
        </View>
      </View>
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
  layout: {
    width: "100%",
    gap: 18,
  },
  layoutWide: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 22,
  },
  navigation: {
    gap: 14,
  },
  navigationWide: {
    width: 246,
    flexShrink: 0,
    minHeight: 650,
    padding: 16,
    borderRadius: 18,
    backgroundColor: "#0B1724",
    borderWidth: 1,
    borderColor: palette.border,
  },
  brandBlock: {
    flexDirection: "row",
    alignItems: "center",
    gap: 11,
  },
  brandCopy: {
    flex: 1,
    gap: 2,
  },
  brand: {
    color: palette.text,
    fontSize: 14,
    fontWeight: "800",
    letterSpacing: 1.1,
  },
  brandSub: {
    color: palette.subtle,
    fontSize: 11,
  },
  navCaption: {
    color: palette.teal,
    fontSize: 10,
    letterSpacing: 1.6,
    fontWeight: "800",
    marginTop: 12,
  },
  navItems: {
    gap: 6,
  },
  navItem: {
    minHeight: 44,
    paddingHorizontal: 11,
    borderRadius: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  navItemActive: {
    backgroundColor: "rgba(87,213,208,0.12)",
    borderWidth: 1,
    borderColor: "rgba(87,213,208,0.24)",
  },
  navItemText: {
    color: palette.muted,
    fontSize: 12,
    fontWeight: "600",
    flex: 1,
  },
  navItemTextActive: {
    color: palette.teal,
    fontWeight: "800",
  },
  mobileNavItems: {
    gap: 8,
    paddingRight: 12,
  },
  mobileNavItem: {
    minHeight: 40,
    flexDirection: "row",
    alignItems: "center",
    gap: 7,
    paddingHorizontal: 12,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: 11,
    backgroundColor: palette.surface,
  },
  mobileNavItemActive: {
    backgroundColor: "rgba(87,213,208,0.12)",
    borderColor: "rgba(87,213,208,0.35)",
  },
  mobileNavText: {
    color: palette.muted,
    fontSize: 11,
    fontWeight: "600",
  },
  sidebarProfile: {
    flexDirection: "row",
    alignItems: "center",
    gap: 9,
    marginTop: "auto",
    paddingTop: 14,
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  avatar: {
    width: 36,
    height: 36,
    borderRadius: 12,
    backgroundColor: palette.tealSoft,
    borderWidth: 1,
    borderColor: palette.border,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: {
    color: palette.teal,
    fontWeight: "800",
    fontSize: 12,
  },
  profileCopy: {
    flex: 1,
    gap: 2,
  },
  profileName: {
    color: palette.text,
    fontSize: 12,
    fontWeight: "700",
  },
  profileHint: {
    color: palette.subtle,
    fontSize: 10,
  },
  mainContent: {
    flex: 1,
    minWidth: 0,
    gap: 20,
  },
  topbar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
    minHeight: 48,
  },
  topbarCopy: {
    flex: 1,
    gap: 3,
  },
  topbarEyebrow: {
    color: palette.teal,
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.8,
  },
  topbarTitle: {
    color: palette.text,
    fontSize: 23,
    fontWeight: "800",
    letterSpacing: -0.5,
  },
  topbarActions: {
    alignItems: "center",
    flexDirection: "row",
    gap: 10,
  },
  connectionIndicator: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 9,
    paddingVertical: 7,
    borderRadius: 20,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
  },
  connectionText: {
    color: palette.muted,
    fontSize: 10,
    fontWeight: "600",
  },
  sectionStack: {
    gap: 16,
  },
  hero: {
    padding: 22,
    borderRadius: 18,
    borderWidth: 1,
    borderColor: "rgba(87,213,208,0.24)",
    backgroundColor: "#132638",
    gap: 12,
  },
  heroTopline: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    flexWrap: "wrap",
    gap: 10,
  },
  eyebrow: {
    color: palette.teal,
    fontSize: 10,
    letterSpacing: 1.4,
    fontWeight: "800",
    textTransform: "uppercase",
  },
  heroTitle: {
    color: palette.text,
    fontSize: 34,
    fontWeight: "900",
    letterSpacing: -1,
  },
  heroCopy: {
    color: palette.muted,
    fontSize: 13,
    lineHeight: 20,
  },
  heroFooter: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 26,
    marginTop: 5,
  },
  heroFact: {
    gap: 3,
  },
  heroFactLabel: {
    color: palette.subtle,
    fontSize: 9,
    letterSpacing: 1.1,
    fontWeight: "800",
  },
  heroFactValue: {
    color: palette.text,
    fontSize: 12,
    fontWeight: "600",
  },
  sectionHeading: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    flexWrap: "wrap",
    gap: 12,
  },
  sectionHeadingText: {
    flex: 1,
    gap: 3,
  },
  sectionTitle: {
    color: palette.text,
    fontSize: 17,
    fontWeight: "800",
  },
  sectionSubtitle: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
  },
  refreshButton: {
    flexDirection: "row",
    alignItems: "center",
    gap: 7,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: 20,
    paddingHorizontal: 11,
    paddingVertical: 8,
  },
  refreshText: {
    color: palette.text,
    fontSize: 11,
    fontWeight: "700",
  },
  metricGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 12,
  },
  metricCard: {
    flexGrow: 1,
    flexBasis: 160,
    backgroundColor: "#172A3B",
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: 15,
    padding: 16,
    minHeight: 112,
    gap: 7,
  },
  metricLabel: {
    color: palette.subtle,
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1,
    textTransform: "uppercase",
  },
  metricValue: {
    color: palette.text,
    fontSize: 26,
    fontWeight: "900",
  },
  metricDetail: {
    color: palette.muted,
    fontSize: 11,
    lineHeight: 16,
  },
  contentPanel: {
    backgroundColor: palette.surface,
    borderColor: palette.border,
    borderWidth: 1,
    borderRadius: 17,
    padding: 19,
    gap: 13,
  },
  panelTitle: {
    color: palette.text,
    fontSize: 16,
    fontWeight: "800",
  },
  panelSubtitle: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
  },
  workflowSteps: {
    gap: 10,
    marginTop: 4,
  },
  workflowStep: {
    flexDirection: "row",
    alignItems: "center",
    gap: 11,
  },
  stepNumber: {
    width: 30,
    height: 30,
    borderRadius: 9,
    backgroundColor: palette.tealSoft,
    alignItems: "center",
    justifyContent: "center",
  },
  stepNumberText: {
    color: palette.teal,
    fontSize: 10,
    fontWeight: "900",
  },
  workflowStepText: {
    color: palette.text,
    fontSize: 12,
    fontWeight: "600",
  },
  searchInput: {
    minHeight: 44,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: palette.border,
    backgroundColor: palette.surfaceInput,
    color: palette.text,
    fontSize: 13,
    paddingHorizontal: 13,
  },
  inventoryHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  inventoryCount: {
    color: palette.muted,
    fontSize: 11,
    fontWeight: "700",
  },
  artifactRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingVertical: 10,
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  artifactIcon: {
    width: 34,
    height: 34,
    borderRadius: 10,
    backgroundColor: palette.tealSoft,
    alignItems: "center",
    justifyContent: "center",
  },
  artifactCopy: {
    flex: 1,
    gap: 3,
    minWidth: 0,
  },
  artifactName: {
    color: palette.text,
    fontSize: 12,
    fontWeight: "700",
  },
  artifactMeta: {
    color: palette.subtle,
    fontSize: 10,
  },
  artifactDate: {
    color: palette.subtle,
    fontSize: 9,
  },
  emptyState: {
    alignItems: "center",
    justifyContent: "center",
    padding: 25,
    gap: 10,
  },
  emptyTitle: {
    color: palette.text,
    fontSize: 14,
    fontWeight: "800",
  },
  emptyCopy: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
    textAlign: "center",
  },
  featurePanel: {
    backgroundColor: "#132638",
    borderColor: "rgba(87,213,208,0.24)",
    borderWidth: 1,
    borderRadius: 17,
    padding: 21,
    gap: 14,
  },
  featureIcon: {
    width: 46,
    height: 46,
    borderRadius: 14,
    backgroundColor: palette.tealSoft,
    alignItems: "center",
    justifyContent: "center",
  },
  featureTags: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 7,
  },
  infoRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 9,
  },
  infoRowText: {
    color: palette.text,
    fontSize: 12,
    fontWeight: "600",
  },
  capabilityList: {
    gap: 12,
  },
  capabilityRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingVertical: 11,
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  capabilityCopy: {
    flex: 1,
    gap: 4,
  },
  capabilityTitle: {
    color: palette.text,
    fontSize: 12,
    fontWeight: "800",
  },
  capabilityDetail: {
    color: palette.muted,
    fontSize: 11,
    lineHeight: 16,
  },
  experimentHeading: {
    flexDirection: "row",
    alignItems: "center",
    gap: 9,
  },
  experimentFacts: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 14,
    marginTop: 8,
  },
  experimentFact: {
    flex: 1,
    minWidth: 140,
    backgroundColor: palette.surfaceRaised,
    borderRadius: 11,
    padding: 13,
    gap: 7,
  },
  factValue: {
    color: palette.text,
    fontSize: 12,
    fontWeight: "700",
  },
  evidenceSummary: {
    flexDirection: "row",
    alignItems: "center",
    gap: 15,
    paddingVertical: 8,
  },
  evidenceCount: {
    color: palette.teal,
    fontSize: 34,
    fontWeight: "900",
  },
  evidenceSummaryCopy: {
    flex: 1,
    gap: 4,
  },
  evidenceSummaryTitle: {
    color: palette.text,
    fontSize: 13,
    fontWeight: "800",
  },
  divider: {
    height: 1,
    backgroundColor: palette.border,
    marginVertical: 2,
  },
  researchDisclaimer: {
    color: palette.subtle,
    fontSize: 11,
    lineHeight: 17,
    textAlign: "center",
    paddingHorizontal: 12,
  },
  pressed: {
    opacity: 0.74,
  },
});
