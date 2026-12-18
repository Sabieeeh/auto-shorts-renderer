import React from 'react';
import { Audio, Sequence, staticFile } from 'remotion';
import { VoxPaper } from '../vox/VoxPaper';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { Hook } from './parts/Hook';
import { Data } from './parts/Data';
import { Map } from './parts/Map';
import { Outro } from './parts/Outro';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';

export const SCENE_LEN = 180;
export const TOTAL_LEN = INTRO_LEN + SCENE_LEN * 4 + OUTRO_LEN;

export const VoxFull: React.FC = () => {
  const hookStart = INTRO_LEN;
  const dataStart = hookStart + SCENE_LEN;
  const mapStart = dataStart + SCENE_LEN;
  const outroStart = mapStart + SCENE_LEN;
  const stingStart = outroStart + SCENE_LEN;

  return (
    <VoxPaper>
      <VoxBoil />
      <Audio src={staticFile('audio/music-bed.mp3')} volume={0.14} />

      <VoxSfx name="whoosh" atFrame={hookStart - 8} volume={0.45} />
      <VoxSfx name="whoosh" atFrame={dataStart - 8} volume={0.45} />
      <VoxSfx name="whoosh" atFrame={mapStart - 8} volume={0.45} />
      <VoxSfx name="whoosh" atFrame={outroStart - 8} volume={0.45} />
      <VoxSfx name="whoosh" atFrame={stingStart - 8} volume={0.4} />

      <Sequence from={0} durationInFrames={INTRO_LEN}>
        <IntroBumper />
      </Sequence>
      <Sequence from={hookStart} durationInFrames={SCENE_LEN}>
        <Hook />
      </Sequence>
      <Sequence from={dataStart} durationInFrames={SCENE_LEN}>
        <Data />
      </Sequence>
      <Sequence from={mapStart} durationInFrames={SCENE_LEN}>
        <Map />
      </Sequence>
      <Sequence from={outroStart} durationInFrames={SCENE_LEN}>
        <Outro />
      </Sequence>
      <Sequence from={stingStart} durationInFrames={OUTRO_LEN}>
        <OutroSting />
      </Sequence>
    </VoxPaper>
  );
};
