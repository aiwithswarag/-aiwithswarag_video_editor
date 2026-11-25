// theme.ts — single source of truth. NEVER inline colors/easings in components.
import { Easing } from "remotion";

export const theme = {
  colors: {
    bg: "#101C30",
    bgAlt: "#17273F",
    primary: "#3478F6", // Swarag brand adaptation; original MIT notice retained.
    accent: "#D4AF62",
    text: "#F7F5EF",
    textDim: "#B9C5D8",
    glow: "rgba(52, 120, 246, 0.2)",
  },
  fonts: {
    display: "Inter",
    body: "Inter",
    mono: "Space Mono",
  },
  ease: {
    out: Easing.bezier(0.16, 1, 0.3, 1), // entrances
    inOut: Easing.bezier(0.83, 0, 0.17, 1), // moves
    in: Easing.bezier(0.7, 0, 0.84, 0), // exits only
  },
  spring: {
    snappy: { damping: 14, stiffness: 160, mass: 0.6 },
    smooth: { damping: 20, stiffness: 90, mass: 1 },
    bouncy: { damping: 11, stiffness: 170, mass: 0.7 },
  },
} as const;
