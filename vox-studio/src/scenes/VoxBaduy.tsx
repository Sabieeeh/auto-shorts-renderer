import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile } from 'remotion';
import scenes from '../data/baduyScenes.json';
import { BADUY } from '../vox/theme-baduy';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { useStepped } from '../vox/useStepped';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';

export const SCENE_LEN = 240;
export const BADUY_TOTAL_LEN = INTRO_LEN + 4 * SCENE_LEN + OUTRO_LEN;

type Scene = { id: string; headline: string; accent: string; narration: string; sfx: string };

const BaduyCard: React.FC<{
  children: React.ReactNode;
  x?: number;
  y?: number;
  rotate?: number;
  style?: React.CSSProperties;
}> = ({ children, x = 220, y = 340, rotate = -2, style }) => (
  <div
    style={{
      position: 'absolute',
      top: y,
      left: x,
      padding: '60px 90px',
      backgroundColor: BADUY.paper,
      border: `6px solid ${BADUY.ink}`,
      boxShadow: `12px 12px 0 ${BADUY.ink}`,
      color: BADUY.ink,
      transform: `rotate(${rotate}deg)`,
      filter: 'url(#vox-boil)',
      ...style,
    }}
  >
    {children}
  </div>
);

const BaduyScene: React.FC<{ scene: Scene; index: number }> = ({ scene, index }) => {
  const a = useStepped(0, 20);
  const rotation = index % 2 === 0 ? -2.5 : 2.5;
  const yShift = 340 + (index % 2) * 80;
  const accentColor = index % 3 === 0 ? BADUY.accent : index % 3 === 1 ? BADUY.accent2 : BADUY.accent3;
  return (
    <AbsoluteFill>
      <Audio src={staticFile(`audio/baduy/${scene.id}.mp3`)} />
      <VoxSfx name={scene.sfx === 'thud' ? 'thud' : 'tick'} atFrame={0} volume={0.6} />
      <BaduyCard x={220} y={yShift} rotate={rotation} style={{ opacity: a }}>
        <div style={{ fontSize: 110, fontWeight: 900, lineHeight: 1.05, maxWidth: 1420 }}>
          {scene.headline}
          <br />
          <span style={{ color: accentColor }}>{scene.accent}</span>
        </div>
      </BaduyCard>
    </AbsoluteFill>
  );
};

const CreditCard: React.FC = () => (
  <div
    style={{
      position: 'absolute',
      bottom: 60,
      right: 60,
      padding: '14px 26px',
      backgroundColor: BADUY.ink,
      color: BADUY.paper,
      fontFamily: BADUY.fontMono,
      fontSize: 26,
      fontWeight: 700,
      letterSpacing: '0.18em',
      border: `4px solid ${BADUY.paper}`,
      boxShadow: `6px 6px 0 ${BADUY.ink}`,
    }}
  >
    @sabihnu
  </div>
);

export const VoxBaduy: React.FC = () => {
  const scenesArr = scenes as Scene[];
  return (
    <AbsoluteFill style={{ backgroundColor: BADUY.paper, fontFamily: BADUY.fontMono, overflow: 'hidden' }}>
      <VoxBoil />
      <Audio src={staticFile('audio/music-bed-long.mp3')} volume={0.12} />

      <Sequence from={0} durationInFrames={INTRO_LEN}>
        <IntroBumper />
      </Sequence>

      {scenesArr.map((scene, i) => (
        <Sequence key={scene.id} from={INTRO_LEN + i * SCENE_LEN} durationInFrames={SCENE_LEN}>
          <BaduyScene scene={scene} index={i} />
        </Sequence>
      ))}

      <Sequence from={INTRO_LEN + scenesArr.length * SCENE_LEN} durationInFrames={OUTRO_LEN}>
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

      <CreditCard />
    </AbsoluteFill>
  );
};
