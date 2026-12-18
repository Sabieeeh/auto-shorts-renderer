import React from 'react';
import { Audio, Sequence, staticFile } from 'remotion';

type SfxName = 'tick' | 'thud' | 'whoosh' | 'intro' | 'outro-sting';

export const VoxSfx: React.FC<{
  name: SfxName;
  atFrame?: number;
  volume?: number;
}> = ({ name, atFrame = 0, volume = 0.65 }) => {
  const len =
    name === 'whoosh' ? 24 :
    name === 'thud' ? 12 :
    name === 'intro' ? 24 :
    name === 'outro-sting' ? 30 : 6;
  return (
    <Sequence from={atFrame} durationInFrames={len}>
      <Audio src={staticFile(`audio/sfx-${name}.mp3`)} volume={volume} />
    </Sequence>
  );
};
