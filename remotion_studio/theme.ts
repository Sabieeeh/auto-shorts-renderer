import {loadFont as loadAnton} from "@remotion/google-fonts/Anton";
import {loadFont as loadElite} from "@remotion/google-fonts/SpecialElite";

export const C = {
  bg: "#1E1F1B",
  paper: "#E5DEC9",
  ink: "#1E1F1B",
  brick: "#C85A32",
} as const;

export const FONT = {
  headline: `${loadAnton().fontFamily}, Impact, sans-serif`,
  body: `${loadElite().fontFamily}, 'Courier New', monospace`,
} as const;

// durasi baku (frame @30fps)
export const T = {enter: 12, exit: 8, stamp: 10, draw: 14} as const;

export const SPRING = {
  snappy: {damping: 14, stiffness: 180, mass: 0.7},
  heavy: {damping: 10, stiffness: 220, mass: 1},
} as const;
