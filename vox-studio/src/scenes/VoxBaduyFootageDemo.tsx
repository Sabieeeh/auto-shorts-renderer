import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile } from 'remotion';
import scenesData from '../data/baduyScenes.json';
import { BADUY } from '../vox/theme-baduy';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';
import { BaduyScene, BaduySceneType } from './VoxBaduy';

export const SCENE_LEN = 240;
export const BADUY_FOOTAGE_DEMO_TOTAL = INTRO_LEN + 4 * SCENE_LEN + OUTRO_LEN;

const demoScenes: BaduySceneType[] = (scenesData as BaduySceneType[]).map((s) => {
  if (s.id === 'b01') return { ...s, footage: 'test1.mp4', footageCaption: 'RAW FOOTAGE TEST', footageStartFrom: 0 };
  if (s.id === 'b03') return { ...s, footage: 'test2.mp4', footageCaption: 'TRIM FROM 00:01', footageStartFrom: 30 };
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
  return (
    <AbsoluteFill style={{ backgroundColor: BADUY.paper, fontFamily: BADUY.fontMono, overflow: 'hidden' }}>
      <VoxBoil />
      <Audio src={staticFile('audio/music-bed-long.mp3')} volume={0.12} />
      <Sequence from={0} durationInFrames={INTRO_LEN}><IntroBumper /></Sequence>
      {demoScenes.map((scene, i) => (
        <Sequence key={scene.id} from={INTRO_LEN + i * SCENE_LEN} durationInFrames={SCENE_LEN}>
          <BaduyScene scene={scene} index={i} />
        </Sequence>
      ))}
      <Sequence from={INTRO_LEN + demoScenes.length * SCENE_LEN} durationInFrames={OUTRO_LEN}>
        <OutroSting />
      </Sequence>
      {demoScenes.map((_, i) => (
        <VoxSfx key={`whoosh-${i}`} name="whoosh" atFrame={INTRO_LEN + i * SCENE_LEN - 8} volume={0.4} />
      ))}
      <VoxSfx name="whoosh" atFrame={INTRO_LEN + demoScenes.length * SCENE_LEN - 8} volume={0.4} />
      <CreditCard />
    </AbsoluteFill>
  );
};
