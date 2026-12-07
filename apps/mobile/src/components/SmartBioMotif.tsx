import { StyleSheet, View } from "react-native";
import Svg, { Circle, Path, Rect } from "react-native-svg";
import { palette } from "../theme/tokens";

/**
 * Original SMARTBIO emblem combining an optical aperture lens,
 * a protective care arc, and a subtle human pulse inflection.
 */
export function SmartBioEmblem({
  size = 40,
  variant = "filled",
}: {
  size?: number;
  variant?: "filled" | "onDark";
}) {
  const bg = variant === "filled" ? palette.teal : "rgba(255, 253, 249, 0.14)";
  const strokeMain = palette.tealText;
  const strokeSoft = variant === "filled" ? "#A8CDC9" : "#D6E8E6";
  const accent = "#D97B60";

  return (
    <View
      accessible={false}
      style={[styles.emblemWrap, { width: size, height: size }]}
    >
      <Svg width={size} height={size} viewBox="0 0 40 40" fill="none">
        <Rect width="40" height="40" rx="12" fill={bg} />
        <Circle
          cx="20"
          cy="20"
          r="11.5"
          stroke={strokeSoft}
          strokeWidth="1.4"
        />
        <Path
          d="M9.5 20.5H15L17.6 14.5L21.4 25.5L24.2 19.5H30.5"
          stroke={strokeMain}
          strokeWidth="1.9"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <Circle cx="27.5" cy="12.5" r="2.2" fill={accent} />
      </Svg>
    </View>
  );
}

/**
 * Understated optical-horizon divider motif used sparingly to anchor
 * editorial sections without clutter.
 */
export function OpticalHorizonMotif({
  tone = "light",
}: {
  tone?: "light" | "onDark";
}) {
  const lineColor =
    tone === "onDark" ? "rgba(255, 253, 249, 0.24)" : palette.border;
  const waveColor = tone === "onDark" ? "#B8DCD8" : palette.sage;
  const dotColor = tone === "onDark" ? "#E2957D" : palette.terracotta;

  return (
    <View accessible={false} style={styles.horizonWrap}>
      <Svg width="100%" height="16" viewBox="0 0 240 16" preserveAspectRatio="none">
        <Path
          d="M0 8 H82 C90 8 92 3 98 3 C104 3 106 13 112 13 C118 13 120 8 128 8 H240"
          stroke={lineColor}
          strokeWidth="1.1"
          fill="none"
        />
        <Path
          d="M82 8 C90 8 92 3 98 3 C104 3 106 13 112 13 C118 13 120 8 128 8"
          stroke={waveColor}
          strokeWidth="1.5"
          strokeLinecap="round"
          fill="none"
        />
        <Circle cx="136" cy="8" r="2.2" fill={dotColor} />
      </Svg>
    </View>
  );
}

const styles = StyleSheet.create({
  emblemWrap: {
    alignItems: "center",
    justifyContent: "center",
  },
  horizonWrap: {
    width: "100%",
    height: 16,
    justifyContent: "center",
  },
});
