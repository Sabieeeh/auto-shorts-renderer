export type Format = "short" | "long";
export type AnchorName = "tl" | "tc" | "tr" | "ml" | "c" | "mr" | "bl" | "bc" | "br";

export const SIZE = {
  short: {w: 1080, h: 1920},
  long: {w: 1920, h: 1080},
} as const;

// Pecahan posisi. Short: area bawah (>~68%) dan kanan sengaja dihindari (UI YouTube + subtitle).
const GRID = {
  short: {x: [0.3, 0.5, 0.7], y: [0.16, 0.4, 0.62]},
  long: {x: [0.12, 0.5, 0.88], y: [0.15, 0.5, 0.85]},
} as const;

const COL: Record<string, 0 | 1 | 2> = {tl: 0, ml: 0, bl: 0, tc: 1, c: 1, bc: 1, tr: 2, mr: 2, br: 2};
const ROW: Record<string, 0 | 1 | 2> = {tl: 0, tc: 0, tr: 0, ml: 1, c: 1, mr: 1, bl: 2, bc: 2, br: 2};

export const anchor = (format: Format, name: AnchorName) => {
  const {w, h} = SIZE[format];
  const g = GRID[format];
  return {x: g.x[COL[name]] * w, y: g.y[ROW[name]] * h};
};
