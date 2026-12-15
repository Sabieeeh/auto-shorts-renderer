export interface WordTimestamp {
  word: string;
  start: number;
  end: number;
}

export interface SfxConfig {
  file: string;
  volume?: number;
  delayFrames?: number;
}

export type ComponentName =
  | 'HookOpener'
  | 'StatCallout'
  | 'DocumentHighlighter'
  | 'TimelineProgression'
  | 'EditorialQuote'
  | 'FastCutBurst'
  | 'FramedMediaCard'
  | 'SplitComparison'
  | 'KineticKeywordWall'
  | 'SoftProductSpotlight';

export interface HookOpenerProps {
  badge?: string;
  headline: string;
  subheadline?: string;
  bgVideoSrc?: string;
  accentColor?: string;
  sfx?: SfxConfig;
}

export interface StatCalloutProps {
  kicker: string;
  targetNumber: number;
  prefix?: string;
  suffix?: string;
  headline: string;
  sourceNote?: string;
  accentColor?: string;
  bgVideoSrc?: string;
  sfx?: SfxConfig;
}

export interface DocumentHighlighterProps {
  sourceTitle: string;
  dateLabel?: string;
  excerptBefore: string;
  highlightedText: string;
  excerptAfter?: string;
  accentColor?: string;
  bgVideoSrc?: string;
  sfx?: SfxConfig;
}

export interface TimelineStep {
  label: string;
  title: string;
  detail?: string;
}

export interface TimelineProgressionProps {
  header: string;
  steps: TimelineStep[];
  accentColor?: string;
  bgVideoSrc?: string;
  sfx?: SfxConfig;
}

export interface EditorialQuoteProps {
  quote: string;
  author: string;
  role?: string;
  accentColor?: string;
  bgVideoSrc?: string;
  sfx?: SfxConfig;
}

export interface FastCutBurstProps {
  klipList: string[];
  intervalSec?: number;
  overlayTag?: string;
  accentColor?: string;
  sfx?: SfxConfig;
}

export interface FramedMediaCardProps {
  mediaSrc: string;
  isVideo?: boolean;
  locationTag?: string;
  caption: string;
  zoomDirection?: 'in' | 'out';
  accentColor?: string;
  sfx?: SfxConfig;
}

export interface SplitComparisonProps {
  topLabel: string;
  topTitle: string;
  topMediaSrc?: string;
  bottomLabel: string;
  bottomTitle: string;
  bottomMediaSrc?: string;
  accentColor?: string;
  sfx?: SfxConfig;
}

export interface KineticKeywordWallProps {
  keywords: string[];
  subtext?: string;
  accentColor?: string;
  sfx?: SfxConfig;
}

export interface SoftProductSpotlightProps {
  badge?: string;
  productName: string;
  benefitLine: string;
  ctaHint?: string;
  productImageSrc?: string;
  accentColor?: string;
  bgVideoSrc?: string;
  sfx?: SfxConfig;
}

export interface SceneItem {
  id: string;
  component: ComponentName;
  start_sec: number;
  end_sec: number;
  sfx?: SfxConfig;
  props: Record<string, any>;
}

export interface DirectorTimeline {
  total_duration_sec: number;
  words: WordTimestamp[];
  scenes: SceneItem[];
}
