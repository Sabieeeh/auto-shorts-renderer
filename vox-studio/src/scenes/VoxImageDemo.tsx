import React from 'react';
import { AbsoluteFill, Sequence } from 'remotion';
import { VoxPaper } from '../vox/VoxPaper';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxImage } from '../vox/VoxImage';
import { useStepped } from '../vox/useStepped';

const IMG_LEN = 100;

const PhotoScene: React.FC<{ src: string; caption: string; rotation: number }> = ({
  src,
  caption,
  rotation,
}) => {
  const a = useStepped(0, 20);
  const yShift = (1 - a) * 40;
  return (
    <AbsoluteFill>
      <VoxImage
        src={src}
        x={460}
        y={100 + yShift}
        width={1000}
        rotate={rotation}
        caption={caption}
        style={{ opacity: a }}
      />
    </AbsoluteFill>
  );
};

export const VoxImageDemo: React.FC = () => {
  return (
    <VoxPaper>
      <VoxBoil />
      <Sequence from={0} durationInFrames={IMG_LEN}>
        <PhotoScene src="peta.svg" caption="THE ORIGINAL MAP" rotation={-2} />
      </Sequence>
      <Sequence from={IMG_LEN} durationInFrames={IMG_LEN}>
        <PhotoScene src="dokumen.svg" caption="THE REPORT" rotation={2} />
      </Sequence>
      <Sequence from={IMG_LEN * 2} durationInFrames={IMG_LEN}>
        <PhotoScene src="foto.svg" caption="THE PHOTO" rotation={-1.5} />
      </Sequence>
    </VoxPaper>
  );
};
