import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile } from 'remotion';
import { BADUY } from '../vox/theme-baduy';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';
import { BaduyScene } from './VoxBaduy';
import {
  BADUY_SCENES, BaduySceneType,
  getSceneOffsets, getOutroStart, getTotalFrames,
} from './baduyTiming';

export const BADUY_FOOTAGE_DEMO_TOTAL = getTotalFrames();

const demoScenes: BaduySceneType[] = BADUY_SCENES.map((s) => {
  if (s.id === 'b01') return {
    ...s, footage: 'test1.mp4', footageCaption: 'RAW FOOTAGE TEST',
    footageStartFrom: 0, footageDelayFrames: 0,
  };
  if (s.id === 'b03') return {
    ...s, footage: 'test2.mp4', footageCaption: 'DELAY 1s + TRIM 00:01',
    footageStartFrom: 30, footageDelayFrames: 30,
  };
  return s;
});

const CreditCard: React.FC = () => (
  <div
    style={{
      position: 'absolute', bottom: 60, right: 60,
      padding: '14px 26px',
      backgroundColor: BADUY.ink,
      color: BADUY.paper,
      fontFamily: BADUY.fontMono,
      fontSize: 26, fontWeight: 700,
      letterSpacing: '0.18em',
      border: `4px solid ${BADUY.paper}`,
      boxShadow: `6px 6px 0 ${BADUY.ink}`,
    }}
  >
    @sabihnu
  </div>
);

export const VoxBaduyFootageDemo: React.FC = () => {
  const offsets = getSceneOffsets();
  const outroStart = getOutroStart();
  return (
    <AbsoluteFill style={{ backgroundColor: BADUY.paper, fontFamily: BADUY.fontMono, overflow: 'hidden' }}>
      <VoxBoil />
      <Audio src={staticFile('audio/music-bed-long.mp3')} volume={0.12} />
      <Sequence from={0} durationInFrames={INTRO_LEN}><IntroBumper /></Sequence>
      {demoScenes.map((scene, i) => (
        <Sequence key={scene.id} from={offsets[i].from} durationInFrames={offsets[i].duration}>
          <BaduyScene scene={scene} index={i} sceneFrames={offsets[i].duration} />
        </Sequence>
      ))}
      <Sequence from={outroStart} durationInFrames={OUTRO_LEN}><OutroSting /></Sequence>
      {offsets.map((o, i) => (
        <VoxSfx key={`whoosh-${i}`} name="whoosh" atFrame={o.from - 8} volume={0.4} />
      ))}
      <VoxSfx name="whoosh" atFrame={outroStart - 8} volume={0.4} />
      <CreditCard />
    </AbsoluteFill>
  );
};
