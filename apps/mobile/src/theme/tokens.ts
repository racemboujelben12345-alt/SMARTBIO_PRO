import { Platform } from "react-native";

export const palette = {
  // Warm editorial ivory & paper surfaces
  background: "#F7F4EE",
  surface: "#FFFDF9",
  surfaceRaised: "#EFEAE0",
  surfaceInput: "#FAF7F2",

  // Hairlines & subtle borders
  border: "#E4DDD0",
  borderStrong: "#B8CFCB",

  // Typography ink hierarchy
  text: "#1C2A2A",
  muted: "#526360",
  subtle: "#7D8B88",

  // Deep biomedical teal
  teal: "#0F4C4C",
  tealLight: "#1A6363",
  tealSoft: "#E6F0EF",
  tealText: "#FFFDF9",

  // Muted sage
  sage: "#5F7D72",
  sageSoft: "#EBF1ED",

  // Restrained terracotta (human warmth & careful attention)
  terracotta: "#B85D43",
  terracottaSoft: "#F7ECE7",
  terracottaText: "#93422B",

  // Soft parchment ochre (pending / caution)
  amber: "#9A6B2F",
  amberSoft: "#FBF3E4",

  // Semantic aliases preserving clean tokens
  blue: "#3C6E71",
  blueSoft: "#E8F0F0",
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
