import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { VOX } from '../vox/theme';
import { VoxSfx } from '../vox/VoxSfx';

export const OUTRO_LEN = 45;

export const OutroSting: React.FC = () => {
  const frame = useCurrentFrame();
  const local = Math.min(Math.floor(frame / 3) / 8, 1);
  return (
    <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
      <VoxSfx name="outro-sting" atFrame={0} volume={0.7} />
      <div
        style={{
          opacity: local,
          transform: `translateY(${(1 - local) * 30}px) rotate(1deg)`,
          textAlign: 'center',
          filter: 'url(#vox-boil)',
        }}
      >
        <div style={{ fontSize: 120, fontWeight: 900, letterSpacing: '0.15em' }}>V O X</div>
        <div style={{ fontSize: 30, fontWeight: 700, marginTop: 14, color: VOX.accent, letterSpacing: '0.2em' }}>
          END OF BRIEF
        </div>
      </div>
    </AbsoluteFill>
  );
};
