import React from 'react';
import { useStepped } from './useStepped';
import { BADUY } from './theme-baduy';

export type MotionGraphicConfig = {
  type: string;
  [k: string]: any;
};

type Props = {
  config: MotionGraphicConfig;
  isShort?: boolean;
  delayFrames?: number;
  bottomOffset?: number;
  style?: React.CSSProperties;
};

const CardFrame: React.FC<{
  children: React.ReactNode;
  isShort: boolean;
  style?: React.CSSProperties;
}> = ({ children, isShort, style }) => (
  <div style={{
    padding: isShort ? '28px 36px' : '22px 30px',
    backgroundColor: BADUY.paper,
    border: `5px solid ${BADUY.ink}`,
    boxShadow: `10px 10px 0 ${BADUY.ink}`,
    fontFamily: BADUY.fontMono,
    color: BADUY.ink,
    display: 'inline-block',
    transform: 'rotate(-1.5deg)',
    ...style,
  }}>
    {children}
  </div>
);

const Counter: React.FC<{ config: any; progress: number; isShort: boolean }> = ({ config, progress, isShort }) => {
  const from = config.from ?? 0;
  const to = config.to ?? 100;
  const value = Math.round(from + (to - from) * progress);
  return (
    <CardFrame isShort={isShort}>
      <div style={{
        fontSize: isShort ? 96 : 76, fontWeight: 900, lineHeight: 1, color: BADUY.accent,
      }}>
        {config.prefix || ''}{value}{config.suffix || ''}
      </div>
      {config.label && (
        <div style={{
          fontSize: isShort ? 24 : 20, fontWeight: 700, marginTop: 10, letterSpacing: '0.08em',
        }}>
          {config.label}
        </div>
      )}
    </CardFrame>
  );
};

const BarCompare: React.FC<{ config: any; progress: number; isShort: boolean }> = ({ config, progress, isShort }) => {
  const lVal = config.leftValue ?? 0;
  const rVal = config.rightValue ?? 0;
  const max = Math.max(lVal, rVal, 1);
  const lW = (lVal / max) * progress * 100;
  const rW = (rVal / max) * progress * 100;
  const bars = [
    { label: config.leftLabel || 'A', value: lVal, width: lW, color: BADUY.accent },
    { label: config.rightLabel || 'B', value: rVal, width: rW, color: BADUY.accent2 },
  ];
  return (
    <CardFrame isShort={isShort}>
      {config.unit && (
        <div style={{ fontSize: isShort ? 22 : 18, fontWeight: 700, marginBottom: 8, letterSpacing: '0.1em' }}>
          {config.unit}
        </div>
      )}
      {bars.map((b, i) => (
        <div key={i} style={{ marginBottom: 14 }}>
          <div style={{ fontSize: isShort ? 26 : 20, fontWeight: 900, marginBottom: 4 }}>
            {b.label}
          </div>
          <div style={{
            height: isShort ? 38 : 28,
            backgroundColor: BADUY.paperShadow,
            border: `2px solid ${BADUY.ink}`,
            position: 'relative',
            width: isShort ? 520 : 420,
          }}>
            <div style={{
              position: 'absolute', top: 0, left: 0, bottom: 0,
              width: `${b.width}%`,
              backgroundColor: b.color,
            }} />
            <div style={{
              position: 'absolute', top: 0, bottom: 0, right: 8,
              display: 'flex', alignItems: 'center',
              fontSize: isShort ? 22 : 18, fontWeight: 900, color: BADUY.ink,
            }}>
              {Math.round(b.value * progress)}
            </div>
          </div>
        </div>
      ))}
    </CardFrame>
  );
};

const StatBig: React.FC<{ config: any; progress: number; isShort: boolean }> = ({ config, progress, isShort }) => {
  const scale = 0.85 + progress * 0.15;
  return (
    <CardFrame isShort={isShort} style={{ transform: `rotate(-1.5deg) scale(${scale})` }}>
      <div style={{
        fontSize: isShort ? 140 : 112, fontWeight: 900, lineHeight: 1, color: BADUY.accent,
      }}>
        {config.value}
      </div>
      {config.label && (
        <div style={{
          fontSize: isShort ? 28 : 22, fontWeight: 700, marginTop: 12, letterSpacing: '0.1em',
        }}>
          {config.label}
        </div>
      )}
    </CardFrame>
  );
};

const Progress: React.FC<{ config: any; progress: number; isShort: boolean }> = ({ config, progress, isShort }) => {
  const from = config.from ?? 0;
  const to = config.to ?? 100;
  const current = from + (to - from) * progress;
  const clamped = Math.max(0, Math.min(100, current));
  return (
    <CardFrame isShort={isShort}>
      {config.label && (
        <div style={{
          fontSize: isShort ? 24 : 20, fontWeight: 700, marginBottom: 10, letterSpacing: '0.06em',
        }}>
          {config.label}
        </div>
      )}
      <div style={{
        width: isShort ? 540 : 440,
        height: isShort ? 44 : 36,
        backgroundColor: BADUY.paperShadow,
        border: `3px solid ${BADUY.ink}`,
        position: 'relative',
      }}>
        <div style={{
          position: 'absolute', top: 0, left: 0, bottom: 0,
          width: `${clamped}%`,
          backgroundColor: BADUY.accent2,
        }} />
      </div>
      <div style={{
        fontSize: isShort ? 44 : 34, fontWeight: 900, marginTop: 10, color: BADUY.accent2,
      }}>
        {Math.round(current)}%
      </div>
    </CardFrame>
  );
};

const Quote: React.FC<{ config: any; progress: number; isShort: boolean }> = ({ config, progress, isShort }) => (
  <div style={{
    padding: isShort ? '28px 36px' : '22px 30px',
    backgroundColor: BADUY.ink,
    color: BADUY.paper,
    fontFamily: BADUY.fontMono,
    fontSize: isShort ? 30 : 24,
    fontWeight: 700,
    letterSpacing: '0.06em',
    lineHeight: 1.3,
    border: `5px solid ${BADUY.paper}`,
    boxShadow: `10px 10px 0 ${BADUY.ink}`,
    opacity: progress,
    maxWidth: isShort ? 760 : 620,
    transform: 'rotate(1.5deg)',
  }}>
    {config.text}
  </div>
);

export const VoxMotionGraphic: React.FC<Props> = ({
  config, isShort = false, delayFrames = 30, bottomOffset, style,
}) => {
  const progress = useStepped(delayFrames, 30);
  const fadeIn = useStepped(Math.max(0, delayFrames - 5), 10);
  let content: React.ReactNode = null;
  if (config.type === 'counter') content = <Counter config={config} progress={progress} isShort={isShort} />;
  else if (config.type === 'barCompare') content = <BarCompare config={config} progress={progress} isShort={isShort} />;
  else if (config.type === 'statBig') content = <StatBig config={config} progress={progress} isShort={isShort} />;
  else if (config.type === 'progress') content = <Progress config={config} progress={progress} isShort={isShort} />;
  else if (config.type === 'quote') content = <Quote config={config} progress={progress} isShort={isShort} />;
  if (!content) return null;
  return (
    <div style={{
      position: 'absolute', inset: 0,
      pointerEvents: 'none',
      display: 'flex', justifyContent: 'center', alignItems: 'flex-end',
      paddingBottom: bottomOffset ?? (isShort ? 280 : 120),
      opacity: fadeIn,
      filter: 'url(#vox-boil)',
      ...style,
    }}>
      <div>{content}</div>
    </div>
  );
};
