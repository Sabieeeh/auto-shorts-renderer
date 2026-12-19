import React from 'react';
import { useStepped } from './useStepped';
import { BADUY } from './theme-baduy';

export type OverlayConfig = {
  type: string;
  text?: string;
  kicker?: string;
  lines?: string[];
  badge?: string;
  value?: string;
  label?: string;
  [key: string]: any;
};

type Props = {
  overlay: OverlayConfig;
  index?: number;
  isShort?: boolean;
  delayFrames?: number;
};

const SIZES = {
  short: {
    margin: 48,
    chapterNumFont: 22, chapterKickerFont: 32, chapterPad: '18px 26px',
    calloutBadgeFont: 20, calloutValueFont: 32, calloutLabelFont: 22,
    calloutPad: '22px 26px', calloutMaxW: 460,
    stampBadgeFont: 26, stampTextFont: 22, stampMaxW: 420,
    footnoteFont: 22, footnoteMaxW: 560,
    bottomSafe: 165,
  },
  wide: {
    margin: 56,
    chapterNumFont: 16, chapterKickerFont: 22, chapterPad: '12px 20px',
    calloutBadgeFont: 14, calloutValueFont: 22, calloutLabelFont: 16,
    calloutPad: '14px 18px', calloutMaxW: 340,
    stampBadgeFont: 18, stampTextFont: 16, stampMaxW: 320,
    footnoteFont: 16, footnoteMaxW: 420,
    bottomSafe: 130,
  },
};

const ChapterOverlay: React.FC<{ overlay: OverlayConfig; index?: number; S: typeof SIZES.short }> = ({ overlay, index, S }) => {
  const kicker = String(overlay.kicker || overlay.text || '').toUpperCase();
  const num = index ? `PART ${String(index).padStart(2, '0')}` : '';
  return (
    <div style={{
      position: 'absolute', top: S.margin, left: S.margin,
      padding: S.chapterPad,
      backgroundColor: BADUY.ink, color: BADUY.paper,
      fontFamily: BADUY.fontMono,
      border: `3px solid ${BADUY.paper}`,
      boxShadow: `5px 5px 0 ${BADUY.ink}`,
      transform: 'rotate(-1.5deg)',
    }}>
      {num && (
        <div style={{ fontSize: S.chapterNumFont, fontWeight: 700, letterSpacing: '0.18em', opacity: 0.65, marginBottom: 3 }}>
          {num}
        </div>
      )}
      <div style={{ fontSize: S.chapterKickerFont, fontWeight: 900, letterSpacing: '0.04em' }}>
        {kicker}
      </div>
    </div>
  );
};

const CalloutOverlay: React.FC<{ overlay: OverlayConfig; S: typeof SIZES.short }> = ({ overlay, S }) => {
  const badge = overlay.badge || '';
  const value = overlay.value || '';
  const label = overlay.label || '';
  return (
    <div style={{
      position: 'absolute', bottom: S.bottomSafe, left: S.margin,
      maxWidth: S.calloutMaxW,
      padding: S.calloutPad,
      backgroundColor: BADUY.paper, color: BADUY.ink,
      fontFamily: BADUY.fontMono,
      border: `4px solid ${BADUY.ink}`,
      boxShadow: `6px 6px 0 ${BADUY.ink}`,
      transform: 'rotate(-1deg)',
    }}>
      {badge && (
        <div style={{
          display: 'inline-block',
          padding: '4px 10px',
          backgroundColor: BADUY.ink, color: BADUY.paper,
          fontSize: S.calloutBadgeFont, fontWeight: 700, letterSpacing: '0.12em',
          marginBottom: 8,
        }}>{badge}</div>
      )}
      {value && (
        <div style={{ fontSize: S.calloutValueFont, fontWeight: 900, lineHeight: 1.1 }}>
          {value}
        </div>
      )}
      {label && (
        <div style={{ fontSize: S.calloutLabelFont, fontWeight: 700, color: BADUY.accent2, marginTop: 6, letterSpacing: '0.04em' }}>
          {label}
        </div>
      )}
    </div>
  );
};

const StampOverlay: React.FC<{ overlay: OverlayConfig; S: typeof SIZES.short }> = ({ overlay, S }) => {
  const badge = overlay.badge || '';
  let text = overlay.text || '';
  if (badge && text.startsWith(badge + ': ')) text = text.slice(badge.length + 2);
  return (
    <div style={{
      position: 'absolute', top: S.margin, right: S.margin,
      maxWidth: S.stampMaxW,
      fontFamily: BADUY.fontMono,
      transform: 'rotate(4deg)',
    }}>
      {badge && (
        <div style={{
          display: 'inline-block',
          padding: '6px 16px',
          backgroundColor: BADUY.accent2, color: BADUY.paper,
          fontSize: S.stampBadgeFont, fontWeight: 900, letterSpacing: '0.15em',
          border: `3px solid ${BADUY.ink}`,
          boxShadow: `4px 4px 0 ${BADUY.ink}`,
          marginBottom: 8,
        }}>{badge}</div>
      )}
      {text && (
        <div style={{
          fontSize: S.stampTextFont, fontWeight: 700, lineHeight: 1.2,
          color: BADUY.ink, backgroundColor: BADUY.paper,
          padding: '8px 14px',
          border: `3px solid ${BADUY.ink}`,
          boxShadow: `4px 4px 0 ${BADUY.ink}`,
          letterSpacing: '0.04em',
        }}>{text}</div>
      )}
    </div>
  );
};

const FootnoteOverlay: React.FC<{ overlay: OverlayConfig; S: typeof SIZES.short }> = ({ overlay, S }) => {
  const text = overlay.text || '';
  return (
    <div style={{
      position: 'absolute', bottom: S.bottomSafe, left: S.margin,
      maxWidth: S.footnoteMaxW,
      padding: '10px 16px',
      backgroundColor: BADUY.ink, color: BADUY.paper,
      fontFamily: BADUY.fontMono,
      fontSize: S.footnoteFont, fontWeight: 700, letterSpacing: '0.06em',
      opacity: 0.92,
      border: `2px solid ${BADUY.paper}`,
    }}>{text}</div>
  );
};

export const VoxOverlay: React.FC<Props> = ({ overlay, index, isShort = false, delayFrames = 18 }) => {
  const a = useStepped(delayFrames, 15);
  const S = isShort ? SIZES.short : SIZES.wide;
  const y = (1 - a) * 18;
  return (
    <div style={{
      position: 'absolute', inset: 0,
      pointerEvents: 'none',
      opacity: a,
      transform: `translateY(${y}px)`,
      filter: 'url(#vox-boil)',
    }}>
      {overlay.type === 'chapter' && <ChapterOverlay overlay={overlay} index={index} S={S} />}
      {overlay.type === 'callout' && <CalloutOverlay overlay={overlay} S={S} />}
      {overlay.type === 'stamp' && <StampOverlay overlay={overlay} S={S} />}
      {overlay.type === 'footnote' && <FootnoteOverlay overlay={overlay} S={S} />}
    </div>
  );
};
