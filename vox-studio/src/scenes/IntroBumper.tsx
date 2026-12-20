import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { VOX } from '../vox/theme';
import { VoxSfx } from '../vox/VoxSfx';

export const INTRO_LEN = 60;

export const IntroBumper: React.FC = () => {
  const frame = useCurrentFrame();
  const step = Math.floor(frame / 3);
  const reveal = Math.min(step / 10, 1);
  return (
    <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
      <VoxSfx name="intro" atFrame={0} volume={0.75} />
      <div
        style={{
          opacity: reveal,
          transform: `scale(${0.92 + reveal * 0.08}) rotate(-2deg)`,
          filter: 'url(#vox-boil)',
          textAlign: 'center',
        }}
      >
        <div style={{ fontSize: 140, fontWeight: 900, letterSpacing: '0.12em', lineHeight: 1 }}>
          S A B I H
        </div>
        <div style={{ fontSize: 36, fontWeight: 700, marginTop: 20, color: VOX.inkSoft, letterSpacing: '0.2em' }}>
          BADUY · KANEKES
        </div>
      </div>
    </AbsoluteFill>
  );
};
