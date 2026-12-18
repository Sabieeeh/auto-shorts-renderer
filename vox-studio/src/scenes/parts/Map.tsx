import React from 'react';
import { AbsoluteFill, Audio, staticFile } from 'remotion';
import { VOX } from '../../vox/theme';
import { VoxCard } from '../../vox/VoxCard';
import { useStepped } from '../../vox/useStepped';

export const Map: React.FC = () => {
  const a = useStepped(0, 15);
  const b = useStepped(40, 15);
  const c = useStepped(90, 20);
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/map.mp3')} />
      <VoxCard x={180} y={140} rotate={-1} sfx="tick" sfxAt={0} style={{ opacity: a }}>
        <div style={{ fontSize: 64, fontWeight: 900 }}>BUT THE NUMBERS</div>
      </VoxCard>
      <VoxCard x={720} y={360} rotate={2} sfx="tick" sfxAt={40} style={{ opacity: b }}>
        <div style={{ fontSize: 64, fontWeight: 900 }}>
          <span style={{ color: VOX.accent }}>NEVER</span> MATCHED
        </div>
      </VoxCard>
      <VoxCard x={260} y={700} rotate={-2} sfx="thud" sfxAt={90} style={{ opacity: c }}>
        <div style={{ fontSize: 72, fontWeight: 900 }}>THE GROUND</div>
      </VoxCard>
    </AbsoluteFill>
  );
};
