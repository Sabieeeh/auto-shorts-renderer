import type {AnchorName, Format} from "./anchors";

type Base = {at: number; dur: number; anchor: AnchorName}; // detik, relatif ke awal adegan

export type CardEl = Base & {
  type: "card";
  headline: string;
  kicker?: string;
  lines?: string[];
  strikeAt?: number; // detik relatif ke awal kartu: coret headline
  rotate?: number;
  width?: number;
  from?: "top" | "left" | "right" | "bottom";
};
export type StatEl = Base & {type: "stat"; value: string; label: string; caption?: string; width?: number; rotate?: number};
export type StampEl = Base & {type: "stamp"; text: string; rotate?: number};
export type FocusEl = Base & {type: "focus"; size?: number; rotate?: number};
export type StudioEl = CardEl | StatEl | StampEl | FocusEl;

export type Scene = {
  id: string;
  start: number; // detik (perkiraan; ganti dengan waktu Whisper)
  end: number;
  clips?: string[]; // hanya catatan footage untuk manusia; overlay tidak memakainya
  elements: StudioEl[];
};

export type StudioProps = {
  format: Format;
  fps: number;
  scenes: Scene[];
  durationInFrames?: number;
  preview?: boolean; // true: latar abu-abu untuk uji still. Produksi: false (transparan)
};
