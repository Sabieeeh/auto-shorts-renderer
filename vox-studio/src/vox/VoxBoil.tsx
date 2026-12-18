import React from 'react';
import { useCurrentFrame } from 'remotion';

export const VoxBoil: React.FC = () => {
  const frame = useCurrentFrame();
  const seed = Math.floor(frame / 2) % 60;
  return (
    <svg width="0" height="0" style={{ position: 'absolute' }}>
      <filter id="vox-boil">
        <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves={2} seed={seed} />
        <feDisplacementMap in="SourceGraphic" scale={3} />
      </filter>
    </svg>
  );
};
