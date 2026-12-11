import { Fragment, useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";
import { useRouter } from "expo-router";
import { RefreshCw, Trash2 } from "lucide-react-native";
import { ScreenShell } from "../../src/components/ScreenShell";
import {
  ActionButton,
  EmptyState,
  Eyebrow,
  HairlineDivider,
  Panel,
  SectionTitle,
  StatusBanner,
  StatusPill,
} from "../../src/components/UiPrimitives";
import { useAuth } from "../../src/context/AuthContext";
import {
  getPipelineStatus,
  getResearchOverview,
  runLocalQualityAudit,
  type PipelineStatus,
  type QualityRunResult,
  type ResearchOverview,
} from "../../src/lib/api";
import {
  deleteResearchSession,
  listResearchSessions,
} from "../../src/lib/researchData";
import {
  formatAnatomicalSite,
  formatIllumination,
  type ResearchSession,
} from "../../src/lib/types";
import { palette, radii, typography } from "../../src/theme/tokens";
import { useLanguage } from "../../src/i18n/LanguageContext";

const FALLBACK_SAFEGUARDS = [
  {
    id: "patient_separation",
    label: "Participants stay strictly separated",
    status: "available_in_python" as const,
    detail:
      "The Python research package ensures no individual appears in both training and test groups.",
  },
  {
    id: "target_provenance",
    label: "Laboratory reference provenance",
    status: "available_in_python" as const,
    detail:
      "Benchmark evaluations require documented laboratory Hemoglobin or Bilirubin references.",
  },
  {
    id: "roi_review",
    label: "Body-area review",
    status: "pending" as const,
    detail:
      "Manual review pilot; automated region detection is not yet validated.",
  },
  {
    id: "mobile_inference",
    label: "Automated biomarker reading",
    status: "unavailable" as const,
    detail:
      "Not available in the mobile app. No estimates or diagnostic results are produced here.",
  },
];

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function ResearchScreen() {
  const { t } = useLanguage();
  const router = useRouter();
  const { session, user } = useAuth();

  const [overview, setOverview] = useState<ResearchOverview | null>(null);
  const [pipeline, setPipeline] = useState<PipelineStatus | null>(null);
  const [sessions, setSessions] = useState<ResearchSession[]>([]);

  const [loadingApi, setLoadingApi] = useState(true);
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);
  const [sessionsError, setSessionsError] = useState<string | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [runningQuality, setRunningQuality] = useState(false);
  const [qualityRun, setQualityRun] = useState<QualityRunResult | null>(null);
  const [qualityRunError, setQualityRunError] = useState<string | null>(null);

  const loadApi = useCallback(async () => {
    setLoadingApi(true);
    setApiError(null);
    if (!session?.access_token) {
      setOverview(null);
      setPipeline(null);
      setApiError(t("Sign in to inspect local research files from the API."));
      setLoadingApi(false);
      return;
    }

    try {
      const [ov, pipe] = await Promise.all([
        getResearchOverview(session.access_token),
        getPipelineStatus(session.access_token),
      ]);
      setOverview(ov);
      setPipeline(pipe);
    } catch (error) {
      setOverview(null);
      setPipeline(null);
      setApiError(
        error instanceof Error
          ? error.message
          : t("The local research server is not currently reachable."),
      );
    } finally {
      setLoadingApi(false);
    }
  }, [session?.access_token]);

  const loadSessions = useCallback(async () => {
    setLoadingSessions(true);
    setSessionsError(null);
    if (!user?.id) {
      setSessions([]);
      setLoadingSessions(false);
      return;
    }

    try {
      const rows = await listResearchSessions(user.id, 25);
      setSessions(rows);
    } catch (error) {
      setSessions([]);
      setSessionsError(
        error instanceof Error
          ? error.message
          : t("Could not load your saved capture records."),
      );
    } finally {
      setLoadingSessions(false);
    }
  }, [user?.id]);

  useEffect(() => {
    loadApi();
    loadSessions();
  }, [loadApi, loadSessions]);

  const onRefresh = async () => {
    setRefreshing(true);
    try {
      await Promise.all([loadApi(), loadSessions()]);
    } finally {
      setRefreshing(false);
    }
  };

  const handleRunQualityAudit = async () => {
    const accessToken = session?.access_token;
    if (!accessToken) {
      setQualityRunError(t("Sign in to run the local Python quality audit."));
      return;
    }

    setRunningQuality(true);
    setQualityRun(null);
    setQualityRunError(null);
    try {
      const result = await runLocalQualityAudit(accessToken);
      setQualityRun(result);
    } catch (error) {
      setQualityRunError(
        error instanceof Error
          ? t(error.message)
          : t("The local Python quality audit could not be completed."),
      );
    } finally {
      setRunningQuality(false);
    }
  };

  const handleDeleteSession = async (id: string) => {
    setDeletingId(id);
    setSessionsError(null);
    try {
      await deleteResearchSession(id);
      setSessions((prev) => prev.filter((item) => item.id !== id));
      setConfirmDeleteId(null);
    } catch (error) {
      setSessionsError(
        error instanceof Error ? t(error.message) : t("Could not remove record."),
      );
    } finally {
      setDeletingId(null);
    }
  };

  const safeguards = pipeline?.capabilities ?? FALLBACK_SAFEGUARDS;
  const qualityCapability = pipeline?.capabilities.find(
    (item) => item.id === "image_quality_audit",
  );
  const qualityRunnerEnabled = qualityCapability?.status === "available_in_python";

  return (
    <ScreenShell refreshing={refreshing} onRefresh={onRefresh}>
      <View style={styles.header}>
        <Eyebrow>{t("Research & results")}</Eyebrow>
        <Text style={styles.title}>{t("Research observatory")}</Text>
        <Text style={styles.subtitle}>
          {t("A transparent view of your capture records, scientific safeguards, and local research files.")}
        </Text>
      </View>

      <Panel style={styles.sectionPanel}>
        <SectionTitle subtitle={t("SMARTBIO clearly distinguishes available study checks from features still in development.")}>
          {t("Results & readiness status")}
        </SectionTitle>

        <StatusBanner
          tone="warning"
          title={t("No automated biomarker results yet")}
          message={t("This application does not compute Hemoglobin or Bilirubin values. A global image-quality audit can run only on a folder configured on the research PC; photos captured on Android are not transferred. Scientific biomarker analysis remains unavailable in the mobile app.")}
        />

        <View style={styles.listCard}>
          {safeguards.map((item, idx) => {
            const pill =
              item.status === "available_in_python"
                ? { label: "In Python", tone: "sage" as const }
                : item.status === "pending"
                  ? { label: "Pending", tone: "amber" as const }
                  : { label: "Unavailable", tone: "terracotta" as const };

            return (
              <Fragment key={item.id}>
                {idx > 0 ? <HairlineDivider /> : null}
                <View style={styles.safeguardRow}>
                  <View style={{ flex: 1, gap: 4 }}>
                    <Text style={styles.itemTitle}>{t(item.label)}</Text>
                    <Text style={styles.itemBody}>{t(item.detail)}</Text>
                  </View>
                  <StatusPill label={t(pill.label)} tone={pill.tone} />
                </View>
              </Fragment>
            );
          })}
        </View>
      </Panel>

      <Panel style={styles.sectionPanel}>
        <SectionTitle subtitle={t("Run the existing Python image-quality audit against a dedicated folder configured on the research PC. This does not process Android capture photos.")}>
          {t("Python image quality audit")}
        </SectionTitle>

        {qualityCapability?.status === "pending" ? (
          <StatusBanner
            tone="info"
            title={t("Local Python runner is not configured")}
            message={t("Set SMARTBIO_QUALITY_INPUT_DIR on the PC that runs the API, then restart the API. Use synthetic or demo images for the first run.")}
          />
        ) : qualityCapability?.status === "unavailable" || !qualityCapability ? (
          <StatusBanner
            tone="info"
            title={t("Python quality audit status is not available")}
            message={t("Connect to the authenticated local API and refresh the pipeline status.")}
          />
        ) : null}

        <ActionButton
          label={runningQuality ? t("Running quality audit…") : t("Run local quality audit")}
          loading={runningQuality}
          disabled={runningQuality || !session?.access_token || !qualityRunnerEnabled}
          onPress={handleRunQualityAudit}
        />

        {qualityRunError ? (
          <StatusBanner
            tone="error"
            title={t("Quality audit could not run")}
            message={qualityRunError}
          />
        ) : null}

        {qualityRun ? (
          <View style={styles.qualityResult}>
            <StatusBanner
              tone="success"
              title={t("Python quality audit completed")}
              message={t("Engineering audit only. These statuses are not clinically validated and do not estimate Hemoglobin or Bilirubin.")}
            />
            <Text style={styles.itemMeta}>
              {t("Run ID")}: {qualityRun.runId.slice(0, 8)}
              {" · "}
              {qualityRun.summary.records} {t("images checked")}
            </Text>
            <View style={styles.qualityStats}>
              <View style={styles.qualityStat}>
                <Text style={styles.qualityStatLabel}>PASS</Text>
                <Text style={styles.qualityStatValue}>
                  {qualityRun.summary.quality_status_counts.PASS}
                </Text>
                <Text style={styles.itemMeta}>
                  {(qualityRun.summary.pass_rate * 100).toFixed(1)}%
                </Text>
              </View>
              <View style={styles.qualityStat}>
                <Text style={styles.qualityStatLabel}>REVIEW</Text>
                <Text style={styles.qualityStatValue}>
                  {qualityRun.summary.quality_status_counts.REVIEW}
                </Text>
                <Text style={styles.itemMeta}>
                  {(qualityRun.summary.review_rate * 100).toFixed(1)}%
                </Text>
              </View>
              <View style={styles.qualityStat}>
                <Text style={styles.qualityStatLabel}>FAIL</Text>
                <Text style={styles.qualityStatValue}>
                  {qualityRun.summary.quality_status_counts.FAIL}
                </Text>
                <Text style={styles.itemMeta}>
                  {(qualityRun.summary.fail_rate * 100).toFixed(1)}%
                </Text>
              </View>
            </View>
            <Text style={styles.itemBody}>{t(qualityRun.summary.note)}</Text>
            <Text style={styles.itemMeta}>
              {t("Generated artifacts")}: quality.csv · summary.json
            </Text>
          </View>
        ) : null}
      </Panel>

      <Panel style={styles.sectionPanel}>
        <View style={styles.sectionHeadRow}>
          <View style={{ flex: 1 }}>
            <SectionTitle subtitle={t("Private acquisition metadata saved by you. Photos remain on your device.")}>
              {t("Your recorded captures")}
            </SectionTitle>
          </View>
          <StatusPill label={t("{{count}} saved").replace("{{count}}", String(sessions.length))} tone="teal" />
        </View>

        {sessionsError ? (
          <StatusBanner
            tone="info"
            title={t("Could not load records")}
            message={sessionsError}
            actionLabel={t("Try again")}
            onAction={loadSessions}
          />
        ) : null}

        {loadingSessions ? (
          <View style={styles.loadingRow}>
            <ActivityIndicator color={palette.teal} />
            <Text style={styles.itemBody}>{t("Loading your recorded captures…")}</Text>
          </View>
        ) : sessions.length === 0 ? (
          <EmptyState
            title={t("No capture records yet")}
            message={t("Use the Capture tab to document your first Hemoglobin or Bilirubin session.")}
            actionLabel={t("Start a capture")}
            onAction={() => router.push("/(tabs)/capture")}
          />
        ) : (
          <View style={styles.listCard}>
            {sessions.map((item, idx) => {
              const confirming = confirmDeleteId === item.id;
              return (
                <Fragment key={item.id}>
                  {idx > 0 ? <HairlineDivider /> : null}
                  <View style={styles.sessionRow}>
                    <View style={styles.sessionTop}>
                      <Text style={styles.itemTitle}>
                        {item.biomarkerBranch === "hemoglobin"
                          ? t("Hemoglobin")
                          : t("Bilirubin")}{" "}
                        · {t(formatAnatomicalSite(item.anatomicalSite))}
                      </Text>
                      <StatusPill
                        label={
                          item.localImageCaptured
                            ? t("Local photo taken")
                            : t("Notes only")
                        }
                        tone={item.localImageCaptured ? "teal" : "neutral"}
                      />
                    </View>

                    <Text style={styles.itemMeta}>
                      {t(formatIllumination(item.illuminationCondition))} ·{" "}
                      {new Date(item.createdAt).toLocaleString()}
                    </Text>

                    {item.notes ? (
                      <Text style={styles.sessionNotes}>{item.notes}</Text>
                    ) : null}

                    <View style={styles.pillRow}>
                      <StatusPill label={t("Quality: Pending")} tone="amber" />
                      <StatusPill label={t("Analysis: Unavailable")} tone="neutral" />
                    </View>

                    {confirming ? (
                      <View style={styles.confirmBox}>
                        <Text style={styles.confirmPrompt}>
                          {t("Remove this capture record from your log?")}
                        </Text>
                        <View style={styles.confirmActions}>
                          <ActionButton
                            label={t("Keep")}
                            variant="secondary"
                            onPress={() => setConfirmDeleteId(null)}
                          />
                          <ActionButton
                            label={t("Remove")}
                            variant="danger"
                            loading={deletingId === item.id}
                            onPress={() => handleDeleteSession(item.id)}
                          />
                        </View>
                      </View>
                    ) : (
                      <Pressable
                        accessibilityRole="button"
                        accessibilityLabel={t("Remove capture record")}
                        onPress={() => setConfirmDeleteId(item.id)}
                        style={styles.removeLink}
                      >
                        <Trash2 color={palette.subtle} size={14} />
                        <Text style={styles.removeLinkText}>{t("Remove record")}</Text>
                      </Pressable>
                    )}
                  </View>
                </Fragment>
              );
            })}
          </View>
        )}
      </Panel>

      <Panel style={styles.sectionPanel}>
        <View style={styles.sectionHeadRow}>
          <View style={{ flex: 1 }}>
            <SectionTitle subtitle={t("Summary of output files produced locally by the Python research engine.")}>
              {t("Local research files")}
            </SectionTitle>
          </View>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={t("Refresh local research files")}
            onPress={loadApi}
            style={styles.iconButton}
          >
            <RefreshCw color={palette.teal} size={16} />
          </Pressable>
        </View>

        {loadingApi ? (
          <View style={styles.loadingRow}>
            <ActivityIndicator color={palette.teal} />
            <Text style={styles.itemBody}>{t("Checking local research server…")}</Text>
          </View>
        ) : apiError ? (
          <StatusBanner
            tone="info"
            title={t("Local server not connected")}
            message={`${apiError} Start the Node.js API locally when you want to view output file counts.`}
            actionLabel={t("Check again")}
            onAction={loadApi}
          />
        ) : overview && overview.artifactCount > 0 ? (
          <View style={styles.artifactWrap}>
            <Text style={styles.itemBody}>{overview.message}</Text>
            <View style={styles.listCard}>
              {overview.artifacts.map((artifact, idx) => (
                <Fragment key={artifact.name}>
                  {idx > 0 ? <HairlineDivider /> : null}
                  <View style={styles.artifactRow}>
                    <Text style={styles.artifactName} numberOfLines={1}>
                      {artifact.name}
                    </Text>
                    <Text style={styles.itemMeta}>
                      {formatBytes(artifact.sizeBytes)}
                    </Text>
                  </View>
                </Fragment>
              ))}
            </View>
          </View>
        ) : (
          <EmptyState
            title={t("No local report files found")}
            message={
              overview?.message ||
              t("When you run experiments in the Python research package, summary file counts appear here without exposing patient records.")
            }
          />
        )}
      </Panel>
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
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
  sectionPanel: {
    gap: 16,
  },
  sectionHeadRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 12,
  },
  iconButton: {
    width: 40,
    height: 40,
    borderRadius: 12,
    backgroundColor: palette.surfaceRaised,
    borderWidth: 1,
    borderColor: palette.border,
    alignItems: "center",
    justifyContent: "center",
  },
  listCard: {
    borderRadius: radii.input,
    backgroundColor: palette.surfaceInput,
    borderWidth: 1,
    borderColor: palette.border,
  },
  safeguardRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 14,
    padding: 15,
  },
  itemTitle: {
    color: palette.text,
    fontSize: 14,
    fontWeight: "700",
  },
  itemBody: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 18,
  },
  itemMeta: {
    color: palette.subtle,
    fontSize: 12,
  },
  loadingRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingVertical: 10,
  },
  sessionRow: {
    padding: 15,
    gap: 8,
  },
  sessionTop: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
    flexWrap: "wrap",
  },
  sessionNotes: {
    color: palette.text,
    fontSize: 13,
    lineHeight: 19,
  },
  pillRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  removeLink: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    alignSelf: "flex-start",
    paddingTop: 4,
  },
  removeLinkText: {
    color: palette.subtle,
    fontSize: 12,
    fontWeight: "600",
  },
  confirmBox: {
    gap: 10,
    paddingTop: 6,
  },
  confirmPrompt: {
    color: palette.terracottaText,
    fontSize: 13,
    fontWeight: "600",
  },
  confirmActions: {
    flexDirection: "row",
    gap: 10,
  },
  artifactWrap: {
    gap: 12,
  },
  qualityResult: {
    gap: 12,
  },
  qualityStats: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  qualityStat: {
    flexGrow: 1,
    minWidth: 88,
    padding: 13,
    gap: 4,
    borderRadius: radii.input,
    backgroundColor: palette.surfaceInput,
    borderWidth: 1,
    borderColor: palette.border,
  },
  qualityStatLabel: {
    color: palette.muted,
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.6,
  },
  qualityStatValue: {
    color: palette.text,
    fontSize: 23,
    fontWeight: "700",
    fontVariant: ["tabular-nums"],
  },
  artifactRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
    padding: 14,
  },
  artifactName: {
    flex: 1,
    color: palette.text,
    fontSize: 13,
    fontWeight: "600",
  },
});
