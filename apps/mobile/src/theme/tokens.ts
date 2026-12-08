import { Platform } from "react-native";

export const palette = {
  // Deep navy research-workbench palette
  background: "#08111C",
  surface: "#111F2F",
  surfaceRaised: "#172A3B",
  surfaceInput: "#0B1724",

  // Cool blue-gray dividers
  border: "rgba(148,163,184,0.17)",
  borderStrong: "rgba(87,213,208,0.32)",

  // High-contrast typography
  text: "#EAF1F8",
  muted: "#A9BBCC",
  subtle: "#8196AA",

  // Cyan primary accent
  teal: "#57D5D0",
  tealLight: "#77A9FF",
  tealSoft: "rgba(87,213,208,0.13)",
  tealText: "#08111C",

  // Semantic status colors
  sage: "#6EE7C1",
  sageSoft: "rgba(16,185,129,0.13)",
  terracotta: "#FF8D9C",
  terracottaSoft: "rgba(244,63,94,0.13)",
  terracottaText: "#FFB2BC",
  amber: "#F7C873",
  amberSoft: "rgba(245,158,11,0.13)",

  blue: "#77A9FF",
  blueSoft: "rgba(119,169,255,0.13)",
  danger: "#FF8D9C",
  dangerSoft: "rgba(244,63,94,0.13)",
};

export const typography = {
  serif: Platform.select({
    ios: "Georgia",
    android: "serif",
    web: "Georgia, 'Times New Roman', serif",
    default: "serif",
  }),
};

export const radii = {
  card: 20,
  panel: 16,
  input: 12,
  pill: 999,
};

export const spacing = {
  xs: 6,
  sm: 10,
  md: 16,
  lg: 24,
  xl: 32,
};
