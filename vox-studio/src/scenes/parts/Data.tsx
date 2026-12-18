import React from 'react';
import { AbsoluteFill, Audio, staticFile } from 'remotion';
import { VOX } from '../../vox/theme';
import { VoxCard } from '../../vox/VoxCard';
import { useStepped } from '../../vox/useStepped';

export const Data: React.FC = () => {
  const a = useStepped(0, 15);
  const b = useStepped(45, 20);
  const bY = (1 - b) * 30;
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/data.mp3')} />
      <VoxCard x={180} y={160} rotate={-2} sfx="tick" sfxAt={0} style={{ opacity: a }}>
        <div style={{ fontSize: 72, fontWeight: 900 }}>
          12 YEARS OF <span style={{ color: VOX.accent }}>DATA</span>
        </div>
      </VoxCard>
      <VoxCard
        x={900}
        y={460}
        rotate={3}
        sfx="thud"
        sfxAt={45}
        style={{ opacity: b, transform: `translateY(${bY}px) rotate(3deg)` }}
      >
        <div style={{ fontSize: 150, fontWeight: 900, lineHeight: 1 }}>
          47% <span style={{ color: VOX.accent }}>→</span> 89%
        </div>
        <div style={{ fontSize: 32, marginTop: 12, color: VOX.inkSoft }}>
          trust in the mapping
        </div>
      </VoxCard>
    </AbsoluteFill>
  );
};
