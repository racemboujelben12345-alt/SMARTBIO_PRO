import { useRef, useState } from "react";
import {
  ActivityIndicator,
  Image,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useRouter } from "expo-router";
import { CameraView, useCameraPermissions } from "expo-camera";
import type { CameraView as CameraViewType } from "expo-camera";
import {
  ArrowLeft,
  ArrowRight,
  Camera,
  Check,
  RefreshCw,
  ShieldCheck,
} from "lucide-react-native";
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
import { createResearchSession } from "../../src/lib/researchData";
import {
  BIOMARKER_OPTIONS,
  ILLUMINATION_OPTIONS,
  ROI_BY_BRANCH,
  formatAnatomicalSite,
  formatIllumination,
  type AnatomicalSite,
  type BiomarkerBranch,
  type IlluminationCondition,
} from "../../src/lib/types";
import { palette, radii, typography } from "../../src/theme/tokens";
import { useLanguage } from "../../src/i18n/LanguageContext";

type CaptureStep = 1 | 2 | 3;

const STEP_LABELS: Array<{ step: CaptureStep; title: string }> = [
  { step: 1, title: "Study focus" },
  { step: 2, title: "Take photo" },
  { step: 3, title: "Review & save" },
];

export default function CaptureScreen() {
  const { t } = useLanguage();
  const router = useRouter();
  const { user, isConfigured } = useAuth();
  const [permission, requestPermission] = useCameraPermissions();
  const cameraRef = useRef<CameraViewType>(null);

  const [step, setStep] = useState<CaptureStep>(1);
  const [branch, setBranch] = useState<BiomarkerBranch>("hemoglobin");
  const [site, setSite] = useState<AnatomicalSite>("conjunctiva");
  const [illumination, setIllumination] =
    useState<IlluminationCondition>("ambient_controlled");
  const [notes, setNotes] = useState("");

  const [photoUri, setPhotoUri] = useState<string | null>(null);
  const [capturing, setCapturing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedSuccess, setSavedSuccess] = useState(false);

  const availableSites = ROI_BY_BRANCH[branch];

  const selectBranch = (nextBranch: BiomarkerBranch) => {
    setBranch(nextBranch);
    setSite(ROI_BY_BRANCH[nextBranch][0].value);
    setSavedSuccess(false);
  };

  const capturePhoto = async () => {
    if (!cameraRef.current || capturing) return;
    setCapturing(true);
    setCameraError(null);
    setSavedSuccess(false);

    try {
      const photo = await cameraRef.current.takePictureAsync({
        quality: 0.9,
        skipProcessing: true,
      });
      if (photo?.uri) {
        setPhotoUri(photo.uri);
      } else {
        setCameraError(t("The camera did not return a photo. Please try again."));
      }
    } catch {
      setCameraError(
        t("Could not take a photo with this device camera. You can still continue and record the session details without a photo."),
      );
    } finally {
      setCapturing(false);
    }
  };

  const saveSessionMetadata = async () => {
    setSaveError(null);
    setSavedSuccess(false);

    if (!user?.id || !isConfigured) {
      setSaveError(
        t("Please sign in with a configured Supabase project before saving a record."),
      );
      return;
    }

    setSaving(true);
    try {
      const platformValue =
        Platform.OS === "android" ||
        Platform.OS === "ios" ||
        Platform.OS === "web"
          ? Platform.OS
          : "unknown";

      await createResearchSession({
        ownerId: user.id,
        biomarkerBranch: branch,
        anatomicalSite: site,
        illuminationCondition: illumination,
        devicePlatform: platformValue,
        localImageCaptured: Boolean(photoUri),
        notes,
      });

      setSavedSuccess(true);
      setNotes("");
    } catch (error) {
      setSaveError(
        error instanceof Error
          ? error.message
          : t("Could not save this record. Please check your connection and try again."),
      );
    } finally {
      setSaving(false);
    }
  };

  const resetForNewCapture = () => {
    setPhotoUri(null);
    setNotes("");
    setCameraError(null);
    setSaveError(null);
    setSavedSuccess(false);
    setStep(1);
  };

  return (
    <ScreenShell keyboardAware>
      <View style={styles.header}>
        <View style={styles.headerCopy}>
          <Eyebrow>{t("Guided capture")}</Eyebrow>
          <Text style={styles.title}>{t("New research capture")}</Text>
          <Text style={styles.subtitle}>
            {t("Follow three simple steps. Any photo you take stays privately on this device.")}
          </Text>
        </View>
        <StatusPill label={t("Device only")} tone="teal" />
      </View>

      <Panel style={styles.stepBarPanel}>
        <View style={styles.stepBar} accessibilityRole="tablist">
          {STEP_LABELS.map((item) => {
            const isCurrent = step === item.step;
            const isCompleted = step > item.step || savedSuccess;
            return (
              <Pressable
                key={item.step}
                accessibilityRole="tab"
                accessibilityState={{ selected: isCurrent }}
                onPress={() => {
                  if (!savedSuccess) setStep(item.step);
                }}
                style={[
                  styles.stepPill,
                  isCurrent && styles.stepPillCurrent,
                  isCompleted && !isCurrent && styles.stepPillDone,
                ]}
              >
                <View
                  style={[
                    styles.stepNum,
                    isCurrent && styles.stepNumCurrent,
                    isCompleted && !isCurrent && styles.stepNumDone,
                  ]}
                >
                  {isCompleted && !isCurrent ? (
                    <Check color={palette.teal} size={12} />
                  ) : (
                    <Text
                      style={[
                        styles.stepNumText,
                        isCurrent && styles.stepNumTextCurrent,
                      ]}
                    >
                      {item.step}
                    </Text>
                  )}
                </View>
                <Text
                  style={[
                    styles.stepLabel,
                    isCurrent && styles.stepLabelCurrent,
                  ]}
                >
                  {t(item.title)}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </Panel>

      {step === 1 ? (
        <Panel style={styles.card}>
          <SectionTitle subtitle={t("Select the research area and lighting conditions before opening the camera.")}>
            {t("Step 1: Study focus")}
          </SectionTitle>

          <View style={styles.fieldBlock}>
            <Text style={styles.questionLabel}>
              {t("Which research focus are you recording?")}
            </Text>
            <View style={styles.optionRow}>
              {BIOMARKER_OPTIONS.map((option) => {
                const active = branch === option.value;
                return (
                  <Pressable
                    key={option.value}
                    accessibilityRole="radio"
                    accessibilityState={{ checked: active }}
                    onPress={() => selectBranch(option.value)}
                    style={[
                      styles.choiceCard,
                      active && styles.choiceCardActive,
                    ]}
                  >
                    <Text
                      style={[
                        styles.choiceTitle,
                        active && styles.choiceTitleActive,
                      ]}
                    >
                      {t(option.label)}
                    </Text>
                    <Text style={styles.choiceSub}>{t(option.description)}</Text>
                  </Pressable>
                );
              })}
            </View>
          </View>

          <HairlineDivider />

          <View style={styles.fieldBlock}>
            <Text style={styles.questionLabel}>{t("Which area are you observing?")}</Text>
            <View style={styles.chipRow}>
              {availableSites.map((item) => {
                const active = site === item.value;
                return (
                  <Pressable
                    key={item.value}
                    accessibilityRole="radio"
                    accessibilityState={{ checked: active }}
                    onPress={() => setSite(item.value)}
                    style={[styles.chip, active && styles.chipActive]}
                  >
                    <Text
                      style={[styles.chipText, active && styles.chipTextActive]}
                    >
                      {t(item.label)}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          </View>

          <HairlineDivider />

          <View style={styles.fieldBlock}>
            <Text style={styles.questionLabel}>{t("How is the lighting?")}</Text>
            <View style={styles.chipRow}>
              {ILLUMINATION_OPTIONS.map((item) => {
                const active = illumination === item.value;
                return (
                  <Pressable
                    key={item.value}
                    accessibilityRole="radio"
                    accessibilityState={{ checked: active }}
                    onPress={() => setIllumination(item.value)}
                    style={[styles.chip, active && styles.chipActive]}
                  >
                    <Text
                      style={[styles.chipText, active && styles.chipTextActive]}
                    >
                      {item.label}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          </View>

          <ActionButton
            label={t("Continue to camera")}
            onPress={() => setStep(2)}
            icon={<ArrowRight color={palette.tealText} size={17} />}
          />
        </Panel>
      ) : null}

      {step === 2 ? (
        <Panel style={styles.card}>
          <SectionTitle subtitle={t("Hold steady in even lighting. Your photo stays on this device and is never uploaded.")}>
            {t("Step 2: Take a local photo")}
          </SectionTitle>

          {cameraError ? (
            <StatusBanner
              tone="warning"
              title={t("Camera notice")}
              message={cameraError}
            />
          ) : null}

          {!permission ? (
            <View style={styles.cameraEmpty}>
              <ActivityIndicator color={palette.teal} />
              <Text style={styles.emptyCopy}>{t("Preparing camera access…")}</Text>
            </View>
          ) : !permission.granted ? (
            <View style={styles.cameraEmpty}>
              <View style={styles.cameraIconBox}>
                <Camera color={palette.teal} size={24} />
              </View>
              <Text style={styles.emptyTitle}>{t("Camera permission needed")}</Text>
              <Text style={styles.emptyCopy}>
                {t("Allow camera access to preview and take a photo on this device. Images are never sent to a server.")}
              </Text>
              <ActionButton
                label={t("Allow camera access")}
                onPress={() => {
                  requestPermission();
                }}
                icon={<Camera color={palette.tealText} size={16} />}
              />
            </View>
          ) : (
            <View style={styles.cameraBlock}>
              <View style={styles.cameraFrame}>
                {photoUri ? (
                  <Image
                    source={{ uri: photoUri }}
                    style={styles.preview}
                    resizeMode="cover"
                  />
                ) : (
                  <CameraView
                    ref={cameraRef}
                    style={styles.camera}
                    facing="back"
                    mode="picture"
                  />
                )}
                <View pointerEvents="none" style={styles.frameGuide}>
                  <View style={styles.cornerTL} />
                  <View style={styles.cornerTR} />
                  <View style={styles.cornerBL} />
                  <View style={styles.cornerBR} />
                </View>
                <View style={styles.cameraTag}>
                  <Text style={styles.cameraTagText}>
                    {photoUri ? t("Saved on device only") : t("Live camera")}
                  </Text>
                </View>
              </View>

              {photoUri ? (
                <ActionButton
                  label={t("Retake photo")}
                  variant="secondary"
                  onPress={() => setPhotoUri(null)}
                  icon={<RefreshCw color={palette.teal} size={16} />}
                />
              ) : (
                <ActionButton
                  label={capturing ? t("Taking photo…") : t("Take photo")}
                  loading={capturing}
                  onPress={capturePhoto}
                  icon={<Camera color={palette.tealText} size={17} />}
                />
              )}
            </View>
          )}

          <View style={styles.navRow}>
            <View style={styles.navHalf}>
              <ActionButton
                label={t("Back")}
                variant="secondary"
                onPress={() => setStep(1)}
                icon={<ArrowLeft color={palette.text} size={16} />}
              />
            </View>
            <View style={styles.navHalf}>
              <ActionButton
                label={photoUri ? t("Review & save") : t("Continue without photo")}
                variant={photoUri ? "primary" : "secondary"}
                onPress={() => setStep(3)}
                icon={
                  <ArrowRight
                    color={photoUri ? palette.tealText : palette.text}
                    size={16}
                  />
                }
              />
            </View>
          </View>
        </Panel>
      ) : null}

      {step === 3 ? (
        <Panel style={styles.card}>
          <SectionTitle subtitle={t("Confirm these study details before adding the record to your private log.")}>
            {t("Step 3: Review and save")}
          </SectionTitle>

          {savedSuccess ? (
            <View style={styles.savedState}>
              <StatusBanner
                tone="success"
                title={t("Capture record saved")}
                message={
                  photoUri
                    ? t("Your session details were saved privately. The photo remains only on this device and was not uploaded.")
                    : t("Your session details were saved privately without a photo. Quality review and biomarker reading remain unavailable.")
                }
              />
              <View style={styles.navRow}>
                <View style={styles.navHalf}>
                  <ActionButton
                    label={t("New capture")}
                    variant="secondary"
                    onPress={resetForNewCapture}
                  />
                </View>
                <View style={styles.navHalf}>
                  <ActionButton
                    label={t("View in Research")}
                    onPress={() => router.push("/(tabs)/research")}
                  />
                </View>
              </View>
            </View>
          ) : (
            <>
              <View style={styles.summaryBox}>
                <View style={styles.summaryRow}>
                  <Text style={styles.summaryKey}>{t("Study focus")}</Text>
                  <Text style={styles.summaryVal}>
                    {branch === "hemoglobin" ? t("Hemoglobin (Hb)") : t("Bilirubin")}
                  </Text>
                </View>
                <HairlineDivider />
                <View style={styles.summaryRow}>
                  <Text style={styles.summaryKey}>{t("Body area")}</Text>
                  <Text style={styles.summaryVal}>
                    {t(formatAnatomicalSite(site))}
                  </Text>
                </View>
                <HairlineDivider />
                <View style={styles.summaryRow}>
                  <Text style={styles.summaryKey}>{t("Lighting")}</Text>
                  <Text style={styles.summaryVal}>
                    {t(formatIllumination(illumination))}
                  </Text>
                </View>
                <HairlineDivider />
                <View style={styles.summaryRow}>
                  <Text style={styles.summaryKey}>{t("Photo")}</Text>
                  <StatusPill
                    label={photoUri ? t("Kept on device") : t("No photo taken")}
                    tone={photoUri ? "teal" : "neutral"}
                  />
                </View>
                <HairlineDivider />
                <View style={styles.summaryRow}>
                  <Text style={styles.summaryKey}>{t("Quality & analysis")}</Text>
                  <StatusPill label={t("Pending / Unavailable")} tone="amber" />
                </View>
              </View>

              <FormField
                label={t("Observation notes (optional)")}
                placeholder={t("e.g., Soft indoor daylight, steady framing")}
                helperText={t("For privacy, please do not enter names, birthdates, or patient ID numbers.")}
                value={notes}
                onChangeText={setNotes}
                multiline
                maxLength={500}
              />

              {saveError ? (
                <StatusBanner
                  tone="error"
                  title={t("Could not save record")}
                  message={saveError}
                />
              ) : null}

              <View style={styles.privacyNote}>
                <ShieldCheck color={palette.sage} size={17} />
                <Text style={styles.privacyText}>
                  {t("Only the non-identifying notes and study settings above are saved. Your photo stays strictly on this device.")}
                </Text>
              </View>

              <View style={styles.navRow}>
                <View style={styles.navHalf}>
                  <ActionButton
                    label={t("Back")}
                    variant="secondary"
                    disabled={saving}
                    onPress={() => setStep(2)}
                    icon={<ArrowLeft color={palette.text} size={16} />}
                  />
                </View>
                <View style={styles.navHalf}>
                  <ActionButton
                    label={t("Save record")}
                    loading={saving}
                    onPress={saveSessionMetadata}
                  />
                </View>
              </View>
            </>
          )}
        </Panel>
      ) : null}
    </ScreenShell>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 12,
  },
  headerCopy: {
    flex: 1,
    gap: 4,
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
    lineHeight: 19,
  },
  stepBarPanel: {
    padding: 8,
  },
  stepBar: {
    flexDirection: "row",
    gap: 6,
  },
  stepPill: {
    flex: 1,
    minHeight: 42,
    borderRadius: radii.input,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 7,
    paddingHorizontal: 8,
  },
  stepPillCurrent: {
    backgroundColor: palette.tealSoft,
  },
  stepPillDone: {
    backgroundColor: palette.sageSoft,
  },
  stepNum: {
    width: 22,
    height: 22,
    borderRadius: 11,
    backgroundColor: palette.surfaceRaised,
    alignItems: "center",
    justifyContent: "center",
  },
  stepNumCurrent: {
    backgroundColor: palette.teal,
  },
  stepNumDone: {
    backgroundColor: palette.surface,
  },
  stepNumText: {
    color: palette.muted,
    fontSize: 11,
    fontWeight: "700",
  },
  stepNumTextCurrent: {
    color: palette.tealText,
  },
  stepLabel: {
    color: palette.muted,
    fontSize: 12,
    fontWeight: "600",
  },
  stepLabelCurrent: {
    color: palette.teal,
    fontWeight: "700",
  },
  card: {
    gap: 18,
  },
  fieldBlock: {
    gap: 10,
  },
  questionLabel: {
    color: palette.text,
    fontSize: 14,
    fontWeight: "700",
  },
  optionRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  choiceCard: {
    flexGrow: 1,
    minWidth: 210,
    padding: 16,
    borderRadius: radii.input,
    backgroundColor: palette.surfaceInput,
    borderWidth: 1,
    borderColor: palette.border,
    gap: 5,
  },
  choiceCardActive: {
    borderColor: palette.teal,
    backgroundColor: palette.tealSoft,
  },
  choiceTitle: {
    color: palette.text,
    fontSize: 15,
    fontWeight: "700",
  },
  choiceTitleActive: {
    color: palette.teal,
  },
  choiceSub: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 17,
  },
  chipRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  chip: {
    minHeight: 42,
    paddingHorizontal: 15,
    paddingVertical: 10,
    borderRadius: radii.pill,
    backgroundColor: palette.surfaceInput,
    borderWidth: 1,
    borderColor: palette.border,
    justifyContent: "center",
  },
  chipActive: {
    backgroundColor: palette.tealSoft,
    borderColor: palette.teal,
  },
  chipText: {
    color: palette.muted,
    fontSize: 13,
    fontWeight: "600",
  },
  chipTextActive: {
    color: palette.teal,
    fontWeight: "700",
  },
  cameraEmpty: {
    minHeight: 210,
    alignItems: "center",
    justifyContent: "center",
    padding: 22,
    gap: 12,
    borderRadius: radii.panel,
    backgroundColor: palette.surfaceInput,
    borderWidth: 1,
    borderColor: palette.border,
  },
  cameraIconBox: {
    width: 52,
    height: 52,
    borderRadius: 16,
    backgroundColor: palette.tealSoft,
    alignItems: "center",
    justifyContent: "center",
  },
  emptyTitle: {
    color: palette.text,
    fontSize: 16,
    fontWeight: "700",
    textAlign: "center",
  },
  emptyCopy: {
    color: palette.muted,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    maxWidth: 360,
  },
  cameraBlock: {
    gap: 14,
  },
  cameraFrame: {
    height: 320,
    borderRadius: 18,
    overflow: "hidden",
    backgroundColor: "#172323",
    borderWidth: 1,
    borderColor: palette.border,
  },
  camera: {
    flex: 1,
  },
  preview: {
    width: "100%",
    height: "100%",
  },
  frameGuide: {
    ...StyleSheet.absoluteFillObject,
  },
  cornerTL: {
    position: "absolute",
    top: 22,
    left: 22,
    width: 28,
    height: 28,
    borderTopWidth: 2,
    borderLeftWidth: 2,
    borderColor: "#FFFDF9",
    borderTopLeftRadius: 6,
  },
  cornerTR: {
    position: "absolute",
    top: 22,
    right: 22,
    width: 28,
    height: 28,
    borderTopWidth: 2,
    borderRightWidth: 2,
    borderColor: "#FFFDF9",
    borderTopRightRadius: 6,
  },
  cornerBL: {
    position: "absolute",
    bottom: 22,
    left: 22,
    width: 28,
    height: 28,
    borderBottomWidth: 2,
    borderLeftWidth: 2,
    borderColor: "#FFFDF9",
    borderBottomLeftRadius: 6,
  },
  cornerBR: {
    position: "absolute",
    bottom: 22,
    right: 22,
    width: 28,
    height: 28,
    borderBottomWidth: 2,
    borderRightWidth: 2,
    borderColor: "#FFFDF9",
    borderBottomRightRadius: 6,
  },
  cameraTag: {
    position: "absolute",
    top: 14,
    left: 14,
    backgroundColor: "rgba(28, 42, 42, 0.78)",
    paddingHorizontal: 11,
    paddingVertical: 5,
    borderRadius: radii.pill,
  },
  cameraTagText: {
    color: "#FFFDF9",
    fontSize: 11,
    fontWeight: "600",
  },
  navRow: {
    flexDirection: "row",
    gap: 10,
  },
  navHalf: {
    flex: 1,
  },
  summaryBox: {
    borderRadius: radii.input,
    backgroundColor: palette.surfaceInput,
    borderWidth: 1,
    borderColor: palette.border,
    paddingHorizontal: 16,
  },
  summaryRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
    paddingVertical: 12,
  },
  summaryKey: {
    color: palette.muted,
    fontSize: 13,
    fontWeight: "600",
  },
  summaryVal: {
    color: palette.text,
    fontSize: 13,
    fontWeight: "700",
  },
  privacyNote: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    padding: 13,
    borderRadius: radii.input,
    backgroundColor: palette.sageSoft,
  },
  privacyText: {
    flex: 1,
    color: palette.text,
    fontSize: 12,
    lineHeight: 18,
  },
  savedState: {
    gap: 16,
  },
});
