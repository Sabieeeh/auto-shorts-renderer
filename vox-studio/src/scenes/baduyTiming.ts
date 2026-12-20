import scenes from '../data/baduyScenes.json';
import durations from '../data/baduyDurations.json';
import { INTRO_LEN } from './IntroBumper';
import { OUTRO_LEN } from './OutroSting';

export const FPS = 30;
// Untuk Shorts: hook di detik 0 → skip intro. Set true kalau mau intro muncul.
export const INCLUDE_INTRO = false;
export const getIntroLen = (): number => (INCLUDE_INTRO ? INTRO_LEN : 0);
// Jeda baseline setelah narasi: 1.5s — cukup untuk beat dokumenter, bukan dead air.
export const SCENE_PADDING_SEC = 1.5;
export const MIN_SCENE_FRAMES = 180;

export type BaduySceneType = {
  id: string;
  headline: string;
  accent: string;
  narration: string;
  sfx: string;
  illustration?: string;
  footage?: string;
  footageIsImage?: boolean;
  footageCaption?: string;
  footageStartFrom?: number;
  footagePlaybackRate?: number;
  footageDelayFrames?: number;
  footageEndFrames?: number;
  overlay?: {
    type: string;
    text?: string;
    kicker?: string;
    lines?: string[];
    badge?: string;
    value?: string;
    label?: string;
    [k: string]: any;
  };
  motionGraphic?: {
    type: string;
    [k: string]: any;
  };
  sceneExtraFrames?: number;
};

export const BADUY_SCENES = scenes as BaduySceneType[];

export const getSceneFrames = (id: string): number => {
  const dur = (durations as Record<string, number>)[id] ?? 6;
  const scene = BADUY_SCENES.find((s) => s.id === id);
  const extra = scene?.sceneExtraFrames ?? 0;
  return Math.max(MIN_SCENE_FRAMES, Math.ceil((dur + SCENE_PADDING_SEC) * FPS) + extra);
};

export const getSceneOffsets = (): { id: string; from: number; duration: number }[] => {
  let cursor = getIntroLen();
  return BADUY_SCENES.map((s) => {
    const duration = getSceneFrames(s.id);
    const entry = { id: s.id, from: cursor, duration };
    cursor += duration;
    return entry;
  });
};

export const getOutroStart = (): number => {
  const offsets = getSceneOffsets();
  const last = offsets[offsets.length - 1];
  return last.from + last.duration;
};

export const getTotalFrames = (): number =>
  getIntroLen() + BADUY_SCENES.reduce((sum, s) => sum + getSceneFrames(s.id), 0) + OUTRO_LEN;
