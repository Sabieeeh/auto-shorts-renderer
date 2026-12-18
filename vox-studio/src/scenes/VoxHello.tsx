import React from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from 'remotion';

const PAPER = '#f4efe1';
const INK = '#111111';
const ACCENT = '#c8321e';

export const VoxHello: React.FC = () => {
  const frame = useCurrentFrame();
  const stepFrame = Math.floor(frame / 3);
  const stepped = Math.min(Math.floor((stepFrame / 18) * 6) / 6, 1);
  const y = (1 - stepped) * 60;
  const opacity = stepped;
  const seed = Math.floor(frame / 2) % 60;

  return (
    <AbsoluteFill style={{ backgroundColor: PAPER, fontFamily: '"Courier New", monospace', overflow: 'hidden' }}>
      <Audio src={staticFile('audio/hello.mp3')} />
      <svg width="0" height="0" style={{ position: 'absolute' }}>
        <filter id="boil">
          <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves={2} seed={seed} />
          <feDisplacementMap in="SourceGraphic" scale={3} />
        </filter>
      </svg>
      <div style={{
        position: 'absolute', top: 340, left: 260, padding: '40px 60px',
        backgroundColor: PAPER, border: `6px solid ${INK}`, boxShadow: `12px 12px 0 ${INK}`,
        fontSize: 88, fontWeight: 900, color: INK, lineHeight: 1.05,
        transform: `translateY(${y}px) rotate(-2deg)`, opacity, filter: 'url(#boil)',
      }}>
        STEP <span style={{ color: ACCENT }}>01</span>
        <br />
        HELLO VOX
      </div>
    </AbsoluteFill>
  );
};
