import { Platform } from "react-native";

export const palette = {
  // Clean blue-and-white research interface
  background: "#F3F7FC",
  surface: "#FFFFFF",
  surfaceRaised: "#EAF1F9",
  surfaceInput: "#F8FAFD",

  // Light blue borders and dividers
  border: "#D8E3F0",
  borderStrong: "#A9C6E8",

  // Readable navy typography
  text: "#172B4D",
  muted: "#526782",
  subtle: "#71839B",

  // Primary scientific blue
  teal: "#175DA8",
  tealLight: "#2475C5",
  tealSoft: "#E5F0FC",
  tealText: "#FFFFFF",

  // Muted sage
  sage: "#3C7A5B",
  sageSoft: "#E7F5EC",

  // Restrained terracotta (human warmth & careful attention)
  terracotta: "#B85D43",
  terracottaSoft: "#F7ECE7",
  terracottaText: "#93422B",

  // Soft parchment ochre (pending / caution)
  amber: "#9A6B2F",
  amberSoft: "#FBF3E4",

  // Semantic aliases preserving clean tokens
  blue: "#175DA8",
  blueSoft: "#E5F0FC",
  danger: "#A94438",
  dangerSoft: "#F9EAE8",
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
