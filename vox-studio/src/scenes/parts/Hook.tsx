import React from 'react';
import { AbsoluteFill, Audio, staticFile } from 'remotion';
import { VOX } from '../../vox/theme';
import { VoxCard } from '../../vox/VoxCard';
import { useStepped } from '../../vox/useStepped';

export const Hook: React.FC = () => {
  const a = useStepped(0, 15);
  const b = useStepped(55, 15);
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/hook.mp3')} />
      <VoxCard x={180} y={260} rotate={-3} sfx="thud" sfxAt={0} style={{ opacity: a }}>
        <div style={{ fontSize: 130, fontWeight: 900, lineHeight: 1 }}>THE MAP</div>
      </VoxCard>
      <VoxCard x={260} y={560} rotate={2} sfx="thud" sfxAt={55} style={{ opacity: b }}>
        <div style={{ fontSize: 130, fontWeight: 900, lineHeight: 1 }}>
          IS <span style={{ color: VOX.accent }}>WRONG</span>
        </div>
      </VoxCard>
    </AbsoluteFill>
  );
};
