import React from 'react';
import { VOX } from '../vox/theme';
import { useStepped } from '../vox/useStepped';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxPaper } from '../vox/VoxPaper';
import { VoxCard } from '../vox/VoxCard';

export const VoxDemo: React.FC = () => {
  const c1 = useStepped(0, 18);
  const c2 = useStepped(60, 18);
  const c3 = useStepped(120, 18);

  const yOf = (p: number) => (1 - p) * 40;

  return (
    <VoxPaper>
      <VoxBoil />

      <VoxCard
        x={180}
        y={160}
        rotate={-2}
        style={{ opacity: c1, transform: `translateY(${yOf(c1)}px) rotate(-2deg)` }}
      >
        <div style={{ fontSize: 78, fontWeight: 900, lineHeight: 1.05 }}>
          WHY THE MAP
          <br />
          <span style={{ color: VOX.accent }}>LIES</span>
        </div>
      </VoxCard>

      <VoxCard
        x={1080}
        y={380}
        rotate={3}
        style={{ opacity: c2, transform: `translateY(${yOf(c2)}px) rotate(3deg)` }}
      >
        <div style={{ fontSize: 56, fontWeight: 900 }}>
          47% <span style={{ color: VOX.accent }}>→</span> 89%
        </div>
        <div style={{ fontSize: 30, marginTop: 10, color: VOX.inkSoft }}>
          dalam 12 tahun
        </div>
      </VoxCard>

      <VoxCard
        x={420}
        y={700}
        rotate={-1}
        style={{ opacity: c3, transform: `translateY(${yOf(c3)}px) rotate(-1deg)` }}
      >
        <div style={{ fontSize: 48, fontWeight: 900 }}>
          IT WAS NEVER ABOUT <span style={{ color: VOX.accent }}>THE DATA</span>
        </div>
      </VoxCard>
    </VoxPaper>
  );
};
