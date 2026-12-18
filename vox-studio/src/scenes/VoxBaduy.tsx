import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile } from 'remotion';
import scenes from '../data/baduyScenes.json';
import { BADUY } from '../vox/theme-baduy';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { VoxFootage } from '../vox/VoxFootage';
import { useStepped } from '../vox/useStepped';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';

export const SCENE_LEN = 240;
export const BADUY_TOTAL_LEN = INTRO_LEN + 4 * SCENE_LEN + OUTRO_LEN;

export type BaduySceneType = {
  id: string;
  headline: string;
  accent: string;
  narration: string;
  sfx: string;
  footage?: string;
  footageCaption?: string;
  footageStartFrom?: number;
};

const BaduyCard: React.FC<{
  children: React.ReactNode;
  x?: number; y?: number; rotate?: number; padding?: string;
  style?: React.CSSProperties;
}> = ({ children, x = 220, y = 340, rotate = -2, padding = '60px 90px', style }) => (
  <div
    style={{
      position: 'absolute', top: y, left: x,
      padding,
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

export const BaduyScene: React.FC<{ scene: BaduySceneType; index: number }> = ({ scene, index }) => {
  const a = useStepped(0, 20);
  const hasFootage = Boolean(scene.footage && scene.footage.length > 0);
  const rotation = index % 2 === 0 ? -2.5 : 2.5;
  const footageRotation = index % 2 === 0 ? -1.5 : 1.5;
  const accentColor =
    index % 3 === 0 ? BADUY.accent : index % 3 === 1 ? BADUY.accent2 : BADUY.accent3;

  const footageWidth = 900;
  const footageX = (1920 - footageWidth - 44) / 2;
  const cardY = hasFootage ? 670 : 340 + (index % 2) * 80;
  const cardFontSize = hasFootage ? 60 : 110;
  const cardPadding = hasFootage ? '30px 60px' : '60px 90px';

  return (
    <AbsoluteFill>
      <Audio src={staticFile(`audio/baduy/${scene.id}.mp3`)} />
      <VoxSfx name={scene.sfx === 'thud' ? 'thud' : 'tick'} atFrame={0} volume={0.6} />

      {hasFootage && (
        <VoxFootage
          src={scene.footage!}
          x={footageX}
          y={80}
          width={footageWidth}
          rotate={footageRotation}
          caption={scene.footageCaption}
          startFrom={scene.footageStartFrom ?? 0}
          sfx="none"
          style={{ opacity: a }}
        />
      )}

      <BaduyCard x={220} y={cardY} rotate={rotation} padding={cardPadding} style={{ opacity: a }}>
        <div style={{ fontSize: cardFontSize, fontWeight: 900, lineHeight: 1.05, maxWidth: 1420 }}>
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

export const VoxBaduy: React.FC = () => {
  const scenesArr = scenes as BaduySceneType[];
  return (
    <AbsoluteFill style={{ backgroundColor: BADUY.paper, fontFamily: BADUY.fontMono, overflow: 'hidden' }}>
      <VoxBoil />
      <Audio src={staticFile('audio/music-bed-long.mp3')} volume={0.12} />
      <Sequence from={0} durationInFrames={INTRO_LEN}><IntroBumper /></Sequence>
      {scenesArr.map((scene, i) => (
        <Sequence key={scene.id} from={INTRO_LEN + i * SCENE_LEN} durationInFrames={SCENE_LEN}>
          <BaduyScene scene={scene} index={i} />
        </Sequence>
      ))}
      <Sequence from={INTRO_LEN + scenesArr.length * SCENE_LEN} durationInFrames={OUTRO_LEN}>
        <OutroSting />
      </Sequence>
      {scenesArr.map((_, i) => (
        <VoxSfx key={`whoosh-${i}`} name="whoosh" atFrame={INTRO_LEN + i * SCENE_LEN - 8} volume={0.4} />
      ))}
      <VoxSfx name="whoosh" atFrame={INTRO_LEN + scenesArr.length * SCENE_LEN - 8} volume={0.4} />
      <CreditCard />
    </AbsoluteFill>
  );
};
