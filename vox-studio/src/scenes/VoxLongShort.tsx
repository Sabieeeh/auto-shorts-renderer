import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile } from 'remotion';
import scenes from '../data/longScenes.json';
import { VOX } from '../vox/theme';
import { VoxPaper } from '../vox/VoxPaper';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { VoxCard } from '../vox/VoxCard';
import { useStepped } from '../vox/useStepped';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';

export const SCENE_LEN = 180;

type Scene = { id: string; headline: string; accent: string; narration: string; sfx: string };

const LongSceneV: React.FC<{ scene: Scene; index: number }> = ({ scene, index }) => {
  const a = useStepped(0, 20);
  const rotation = index % 2 === 0 ? -2.5 : 2.5;
  const yShift = 680 + (index % 3) * 60;
  const sfxName = (scene.sfx === 'thud' ? 'thud' : 'tick') as 'thud' | 'tick';
  return (
    <AbsoluteFill>
      <Audio src={staticFile(`audio/long/${scene.id}.mp3`)} />
      <VoxCard
        x={60}
        y={yShift}
        rotate={rotation}
        sfx={sfxName}
        sfxAt={0}
        style={{ opacity: a, padding: '70px 55px' }}
      >
        <div style={{ fontSize: 88, fontWeight: 900, lineHeight: 1.1, maxWidth: 860 }}>
          {scene.headline}
          <br />
          <span style={{ color: VOX.accent }}>{scene.accent}</span>
        </div>
      </VoxCard>
    </AbsoluteFill>
  );
};

export const VoxLongShort: React.FC = () => {
  const scenesArr = scenes as Scene[];
  return (
    <VoxPaper>
      <VoxBoil />
      <Audio src={staticFile('audio/music-bed-long.mp3')} volume={0.14} />
      <Sequence from={0} durationInFrames={INTRO_LEN}>
        <IntroBumper />
      </Sequence>
      {scenesArr.map((scene, i) => (
        <Sequence
          key={scene.id}
          from={INTRO_LEN + i * SCENE_LEN}
          durationInFrames={SCENE_LEN}
        >
          <LongSceneV scene={scene} index={i} />
        </Sequence>
      ))}
      <Sequence
        from={INTRO_LEN + scenesArr.length * SCENE_LEN}
        durationInFrames={OUTRO_LEN}
      >
        <OutroSting />
      </Sequence>
      {scenesArr.map((_, i) => (
        <VoxSfx
          key={`whoosh-${i}`}
          name="whoosh"
          atFrame={INTRO_LEN + i * SCENE_LEN - 8}
          volume={0.4}
        />
      ))}
      <VoxSfx
        name="whoosh"
        atFrame={INTRO_LEN + scenesArr.length * SCENE_LEN - 8}
        volume={0.4}
      />
    </VoxPaper>
  );
};
