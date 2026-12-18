import React from 'react';
import { AbsoluteFill, Sequence } from 'remotion';
import { VoxPaper } from '../vox/VoxPaper';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxFootage } from '../vox/VoxFootage';
import { useStepped } from '../vox/useStepped';

const CLIP_LEN = 120;

const ClipScene: React.FC<{
  src: string;
  caption: string;
  rotation: number;
  startFrom?: number;
}> = ({ src, caption, rotation, startFrom = 0 }) => {
  const a = useStepped(0, 20);
  const yShift = (1 - a) * 40;
  return (
    <AbsoluteFill>
      <VoxFootage
        src={src}
        x={460}
        y={100 + yShift}
        width={1000}
        rotate={rotation}
        caption={caption}
        startFrom={startFrom}
        style={{ opacity: a }}
      />
    </AbsoluteFill>
  );
};

export const VoxFootageDemo: React.FC = () => {
  return (
    <VoxPaper>
      <VoxBoil />
      <Sequence from={0} durationInFrames={CLIP_LEN}>
        <ClipScene src="test1.mp4" caption="RAW FOOTAGE — 00:00" rotation={-2} />
      </Sequence>
      <Sequence from={CLIP_LEN} durationInFrames={CLIP_LEN}>
        <ClipScene
          src="test2.mp4"
          caption="TRIM FROM 00:01"
          rotation={2}
          startFrom={30}
        />
      </Sequence>
    </VoxPaper>
  );
};
