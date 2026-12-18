import React from 'react';
import { AbsoluteFill, Audio, staticFile } from 'remotion';
import { VOX } from '../../vox/theme';
import { VoxCard } from '../../vox/VoxCard';
import { useStepped } from '../../vox/useStepped';

export const Outro: React.FC = () => {
  const a = useStepped(0, 20);
  const b = useStepped(60, 20);
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/outro.mp3')} />
      <VoxCard
        x={260}
        y={340}
        rotate={-2}
        sfx="thud"
        sfxAt={0}
        style={{ opacity: a, padding: '60px 80px' }}
      >
        <div style={{ fontSize: 120, fontWeight: 900, lineHeight: 1 }}>
          IT'S NEVER ABOUT
          <br />
          <span style={{ color: VOX.accent }}>THE DATA</span>
        </div>
      </VoxCard>
      <VoxCard
        x={280}
        y={820}
        rotate={1}
        sfx="tick"
        sfxAt={60}
        style={{ opacity: b, padding: '20px 40px' }}
      >
        <div style={{ fontSize: 32, fontWeight: 700 }}>next: who draws the lines?</div>
      </VoxCard>
    </AbsoluteFill>
  );
};
