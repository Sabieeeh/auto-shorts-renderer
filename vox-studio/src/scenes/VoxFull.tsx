import React from 'react';
import { Audio, Sequence, staticFile } from 'remotion';
import { VoxPaper } from '../vox/VoxPaper';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { Hook } from './parts/Hook';
import { Data } from './parts/Data';
import { Map } from './parts/Map';
import { Outro } from './parts/Outro';

export const SCENE_LEN = 180;

export const VoxFull: React.FC = () => {
  return (
    <VoxPaper>
      <VoxBoil />
      <Audio src={staticFile('audio/music-bed.mp3')} volume={0.14} />

      <VoxSfx name="whoosh" atFrame={SCENE_LEN - 8} volume={0.45} />
      <VoxSfx name="whoosh" atFrame={SCENE_LEN * 2 - 8} volume={0.45} />
      <VoxSfx name="whoosh" atFrame={SCENE_LEN * 3 - 8} volume={0.45} />

      <Sequence from={0} durationInFrames={SCENE_LEN}>
        <Hook />
      </Sequence>
      <Sequence from={SCENE_LEN} durationInFrames={SCENE_LEN}>
        <Data />
      </Sequence>
      <Sequence from={SCENE_LEN * 2} durationInFrames={SCENE_LEN}>
        <Map />
      </Sequence>
      <Sequence from={SCENE_LEN * 3} durationInFrames={SCENE_LEN}>
        <Outro />
      </Sequence>
    </VoxPaper>
  );
};
