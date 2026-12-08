import type { ReactNode } from "react";
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import type { StyleProp, TextInputProps, ViewStyle } from "react-native";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Info,
} from "lucide-react-native";
import { palette, radii, typography } from "../theme/tokens";

export function Panel({
  children,
  style,
}: {
  children: ReactNode;
  style?: StyleProp<ViewStyle>;
}) {
  return <View style={[styles.panel, style]}>{children}</View>;
}

export function Eyebrow({ children }: { children: ReactNode }) {
  return <Text style={styles.eyebrow}>{children}</Text>;
}

export function SectionTitle({
  children,
  subtitle,
}: {
  children: ReactNode;
  subtitle?: string;
}) {
  return (
    <View style={styles.sectionTitleWrap}>
      <Text style={styles.sectionTitle}>{children}</Text>
      {subtitle ? <Text style={styles.sectionSubtitle}>{subtitle}</Text> : null}
    </View>
  );
}

export function HairlineDivider() {
  return <View style={styles.divider} />;
}

export type BannerTone = "info" | "success" | "warning" | "error";

export function StatusBanner({
  tone,
  title,
  message,
  actionLabel,
  onAction,
}: {
  tone: BannerTone;
  title?: string;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  const toneMap = {
    info: {
      bg: palette.sageSoft,
      border: "rgba(110,231,193,0.28)",
      accent: palette.sage,
      Icon: Info,
    },
    success: {
      bg: palette.tealSoft,
      border: "rgba(87,213,208,0.28)",
      accent: palette.teal,
      Icon: CheckCircle2,
    },
    warning: {
      bg: palette.amberSoft,
      border: "rgba(247,200,115,0.28)",
      accent: palette.amber,
      Icon: AlertTriangle,
    },
    error: {
      bg: palette.terracottaSoft,
      border: "rgba(255,141,156,0.28)",
      accent: palette.terracottaText,
      Icon: AlertCircle,
    },
  }[tone];

  const Icon = toneMap.Icon;

  return (
    <View
      accessibilityRole="alert"
      style={[
        styles.banner,
        { backgroundColor: toneMap.bg, borderColor: toneMap.border },
      ]}
    >
      <Icon color={toneMap.accent} size={17} style={styles.bannerIcon} />
      <View style={styles.bannerBody}>
        {title ? (
          <Text style={[styles.bannerTitle, { color: toneMap.accent }]}>
            {title}
          </Text>
        ) : null}
        <Text style={styles.bannerMessage}>{message}</Text>
        {actionLabel && onAction ? (
          <Pressable
            accessibilityRole="button"
            onPress={onAction}
            style={styles.bannerAction}
          >
            <Text style={[styles.bannerActionText, { color: toneMap.accent }]}>
              {actionLabel}
            </Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

export function ActionButton({
  label,
  onPress,
  variant = "primary",
  loading = false,
  disabled = false,
  icon,
  accessibilityHint,
}: {
  label: string;
  onPress: () => void;
  variant?: "primary" | "secondary" | "danger" | "ghost";
  loading?: boolean;
  disabled?: boolean;
  icon?: ReactNode;
  accessibilityHint?: string;
}) {
  const isDisabled = disabled || loading;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityHint={accessibilityHint}
      accessibilityState={{ disabled: isDisabled, busy: loading }}
      disabled={isDisabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.buttonBase,
        variant === "primary" && styles.buttonPrimary,
        variant === "secondary" && styles.buttonSecondary,
        variant === "danger" && styles.buttonDanger,
        variant === "ghost" && styles.buttonGhost,
        pressed && !isDisabled && styles.buttonPressed,
        isDisabled && styles.buttonDisabled,
      ]}
    >
      {loading ? (
        <ActivityIndicator
          size="small"
          color={
            variant === "primary"
              ? palette.tealText
              : variant === "danger"
                ? palette.terracottaText
                : palette.teal
          }
        />
      ) : (
        icon
      )}
      <Text
        style={[
          styles.buttonText,
          variant === "primary" && styles.buttonTextPrimary,
          variant === "secondary" && styles.buttonTextSecondary,
          variant === "danger" && styles.buttonTextDanger,
          variant === "ghost" && styles.buttonTextGhost,
        ]}
      >
        {label}
      </Text>
    </Pressable>
  );
}

export function FormField({
  label,
  helperText,
  rightSlot,
  ...inputProps
}: TextInputProps & {
  label: string;
  helperText?: string;
  rightSlot?: ReactNode;
}) {
  return (
    <View style={styles.fieldGroup}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <View style={styles.inputRow}>
        <TextInput
          placeholderTextColor={palette.subtle}
          accessibilityLabel={label}
          {...inputProps}
          style={[
            styles.input,
            inputProps.multiline && styles.inputMultiline,
            inputProps.style,
          ]}
        />
        {rightSlot ? <View style={styles.inputRight}>{rightSlot}</View> : null}
      </View>
      {helperText ? <Text style={styles.fieldHelper}>{helperText}</Text> : null}
    </View>
  );
}

export function StatusPill({
  label,
  tone = "neutral",
}: {
  label: string;
  tone?: "teal" | "sage" | "blue" | "amber" | "terracotta" | "danger" | "neutral";
}) {
  const map = {
    teal: { bg: palette.tealSoft, color: palette.teal },
    sage: { bg: palette.sageSoft, color: palette.sage },
    blue: { bg: palette.sageSoft, color: palette.sage },
    amber: { bg: palette.amberSoft, color: palette.amber },
    terracotta: { bg: palette.terracottaSoft, color: palette.terracottaText },
    danger: { bg: palette.terracottaSoft, color: palette.terracottaText },
    neutral: { bg: palette.surfaceRaised, color: palette.muted },
  }[tone];

  return (
    <View style={[styles.pill, { backgroundColor: map.bg }]}>
      <Text style={[styles.pillText, { color: map.color }]}>{label}</Text>
    </View>
  );
}

export function EmptyState({
  icon,
  title,
  message,
  actionLabel,
  onAction,
}: {
  icon?: ReactNode;
  title: string;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <View style={styles.empty}>
      {icon ? <View style={styles.emptyIcon}>{icon}</View> : null}
      <Text style={styles.emptyTitle}>{title}</Text>
      <Text style={styles.emptyMessage}>{message}</Text>
      {actionLabel && onAction ? (
        <View style={styles.emptyAction}>
          <ActionButton
            label={actionLabel}
            onPress={onAction}
            variant="secondary"
          />
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  panel: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radii.panel,
    padding: 20,
  },
  eyebrow: {
    color: palette.sage,
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.1,
    textTransform: "uppercase",
  },
  sectionTitleWrap: {
    gap: 4,
  },
  sectionTitle: {
    color: palette.text,
    fontFamily: typography.serif,
    fontSize: 21,
    fontWeight: "600",
    letterSpacing: -0.2,
  },
  sectionSubtitle: {
    color: palette.muted,
    fontSize: 13,
    lineHeight: 19,
  },
  divider: {
    height: 1,
    backgroundColor: palette.border,
  },
  banner: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 11,
    padding: 14,
    borderRadius: radii.input,
    borderWidth: 1,
  },
  bannerIcon: {
    marginTop: 2,
  },
  bannerBody: {
    flex: 1,
    gap: 4,
  },
  bannerTitle: {
    fontSize: 13,
    fontWeight: "700",
  },
  bannerMessage: {
    color: palette.text,
    fontSize: 13,
    lineHeight: 19,
  },
  bannerAction: {
    alignSelf: "flex-start",
    paddingVertical: 4,
    marginTop: 2,
  },
  bannerActionText: {
    fontSize: 13,
    fontWeight: "700",
  },
  buttonBase: {
    minHeight: 48,
    borderRadius: radii.input,
    paddingHorizontal: 18,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
  },
  buttonPrimary: {
    backgroundColor: palette.teal,
  },
  buttonSecondary: {
    backgroundColor: palette.surfaceRaised,
    borderWidth: 1,
    borderColor: palette.border,
  },
  buttonDanger: {
    backgroundColor: palette.terracottaSoft,
    borderWidth: 1,
    borderColor: "rgba(255,141,156,0.28)",
  },
  buttonGhost: {
    backgroundColor: "transparent",
  },
  buttonPressed: {
    opacity: 0.85,
  },
  buttonDisabled: {
    opacity: 0.55,
  },
  buttonText: {
    fontSize: 14,
    fontWeight: "700",
  },
  buttonTextPrimary: {
    color: palette.tealText,
  },
  buttonTextSecondary: {
    color: palette.text,
  },
  buttonTextDanger: {
    color: palette.terracottaText,
  },
  buttonTextGhost: {
    color: palette.teal,
  },
  fieldGroup: {
    gap: 7,
  },
  fieldLabel: {
    color: palette.text,
    fontSize: 13,
    fontWeight: "600",
  },
  inputRow: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: palette.surfaceInput,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radii.input,
  },
  input: {
    flex: 1,
    minHeight: 48,
    color: palette.text,
    fontSize: 15,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  inputMultiline: {
    minHeight: 88,
    textAlignVertical: "top",
  },
  inputRight: {
    paddingRight: 12,
  },
  fieldHelper: {
    color: palette.muted,
    fontSize: 12,
    lineHeight: 17,
  },
  pill: {
    alignSelf: "flex-start",
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: radii.pill,
  },
  pillText: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.2,
  },
  empty: {
    alignItems: "center",
    justifyContent: "center",
    padding: 26,
    gap: 10,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radii.panel,
    backgroundColor: palette.surfaceInput,
  },
  emptyIcon: {
    width: 44,
    height: 44,
    borderRadius: 14,
    backgroundColor: palette.surfaceRaised,
    alignItems: "center",
    justifyContent: "center",
  },
  emptyTitle: {
    color: palette.text,
    fontSize: 15,
    fontWeight: "700",
    textAlign: "center",
  },
  emptyMessage: {
    color: palette.muted,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    maxWidth: 420,
  },
  emptyAction: {
    marginTop: 6,
  },
});
