import React from 'react';
import { AbsoluteFill, Audio, Sequence, Loop, staticFile } from 'remotion';
import { BADUY } from '../vox/theme-baduy';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { VoxFootage } from '../vox/VoxFootage';
import { VoxOverlay } from '../vox/VoxOverlay';
import { VoxIllustration } from '../vox/VoxIllustration';
import { VoxMotionGraphic } from '../vox/VoxMotionGraphic';
import { VoxImage } from '../vox/VoxImage';
import { useStepped } from '../vox/useStepped';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';
import {
  BADUY_SCENES, BaduySceneType,
  getSceneOffsets, getOutroStart, getTotalFrames, getIntroLen,
} from './baduyTiming';

export const BADUY_SHORT_TOTAL_LEN = getTotalFrames();

const BaduyCardV: React.FC<{
  children: React.ReactNode;
  x?: number; y?: number; rotate?: number; padding?: string;
  style?: React.CSSProperties;
}> = ({ children, x = 60, y = 600, rotate = -2, padding = '70px 55px', style }) => (
  <div
    style={{
      position: 'absolute', top: y, left: x, padding,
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

const FootageBoxV: React.FC<{
  scene: BaduySceneType; index: number; x: number; y: number; width: number;
}> = ({ scene, index, x, y, width }) => {
  const a = useStepped(0, 15);
  const rotation = index % 2 === 0 ? -1.5 : 1.5;
  if (scene.footageIsImage) {
    return (
    <VoxImage
      src={scene.footage!}
      x={x} y={y} width={width} rotate={rotation}
      caption={scene.overlay ? undefined : scene.footageCaption}
      sfx="none"
      style={{ opacity: a }}
    />
  );
  }
  return (
    <VoxFootage
      src={scene.footage!}
      x={x} y={y} width={width} rotate={rotation}
      caption={scene.overlay ? undefined : scene.footageCaption}
      startFrom={scene.footageStartFrom ?? 0}
      playbackRate={scene.footagePlaybackRate}
      sfx="none"
      style={{ opacity: a }}
    />
  );
};

const BaduySceneV: React.FC<{
  scene: BaduySceneType; index: number; sceneFrames: number;
}> = ({ scene, index, sceneFrames }) => {
  const a = useStepped(0, 20);
  const hasFootage = Boolean(scene.footage && scene.footage.length > 0);
  const rotation = index % 2 === 0 ? -2.5 : 2.5;
  const accentColor =
    index % 3 === 0 ? BADUY.accent : index % 3 === 1 ? BADUY.accent2 : BADUY.accent3;

  const footageWidth = 900;
  const footageX = (1080 - footageWidth - 44) / 2;
  const cardY = hasFootage ? 820 : 560 + (index % 2) * 80;
  const cardFontSize = hasFootage ? 58 : 82;
  const cardPadding = hasFootage ? '30px 50px' : '70px 55px';

  const footageDelay = scene.footageDelayFrames ?? 0;
  const footageEnd = scene.footageEndFrames;
  const footageDuration = footageEnd !== undefined
    ? Math.max(1, footageEnd - footageDelay)
    : Math.max(1, sceneFrames - footageDelay);

  return (
    <AbsoluteFill>
      <Audio src={staticFile(`audio/baduy/${scene.id}.mp3`)} volume={0.65} />
      <VoxSfx name={scene.sfx === 'thud' ? 'thud' : 'tick'} atFrame={0} volume={0.6} />

      {scene.illustration && (
        <VoxIllustration
          src={scene.illustration}
          corner={scene.overlay?.type === 'stamp' ? 'tl' : 'tr'}
          isShort={true}
        />
      )}

      {hasFootage && footageDelay < sceneFrames && (
        <Sequence from={footageDelay} durationInFrames={footageDuration}>
          <FootageBoxV scene={scene} index={index} x={footageX} y={200} width={footageWidth} />
        </Sequence>
      )}

      <BaduyCardV x={60} y={cardY} rotate={rotation} padding={cardPadding} style={{ opacity: a }}>
        <div style={{ fontSize: cardFontSize, fontWeight: 900, lineHeight: 1.15, maxWidth: 860 }}>
          {scene.headline}
          <br />
          <span style={{ color: accentColor }}>{scene.accent}</span>
        </div>
      </BaduyCardV>
          {scene.overlay && (
        <VoxOverlay overlay={scene.overlay} index={index + 1} isShort={true} delayFrames={18} />
      )}
          {scene.motionGraphic && (
        <VoxMotionGraphic config={scene.motionGraphic} isShort={true} delayFrames={30} bottomOffset={scene.overlay?.type === 'callout' ? 520 : undefined} />
      )}
</AbsoluteFill>
  );
};

const CreditCardV: React.FC = () => (
  <div
    style={{
      position: 'absolute', bottom: 70, right: 60,
      padding: '16px 30px',
      backgroundColor: BADUY.ink,
      color: BADUY.paper,
      fontFamily: BADUY.fontMono,
      fontSize: 30, fontWeight: 700,
      letterSpacing: '0.18em',
      border: `4px solid ${BADUY.paper}`,
      boxShadow: `6px 6px 0 ${BADUY.ink}`,
    }}
  >
    @sabihnu
  </div>
);

export const VoxBaduyShort: React.FC = () => {
  const offsets = getSceneOffsets();
  const outroStart = getOutroStart();
  return (
    <AbsoluteFill style={{ backgroundColor: BADUY.paper, fontFamily: BADUY.fontMono, overflow: 'hidden' }}>
      <VoxBoil />
      <Loop durationInFrames={900}><Audio src={staticFile('audio/music-bed-long.mp3')} volume={0.12} /></Loop>
      {getIntroLen() > 0 && <Sequence from={0} durationInFrames={INTRO_LEN}><IntroBumper /></Sequence>}
      {BADUY_SCENES.map((scene, i) => (
        <Sequence key={scene.id} from={offsets[i].from} durationInFrames={offsets[i].duration}>
          <BaduySceneV scene={scene} index={i} sceneFrames={offsets[i].duration} />
        </Sequence>
      ))}
      <Sequence from={outroStart} durationInFrames={OUTRO_LEN}><OutroSting /></Sequence>
      {offsets.map((o, i) => (
        <VoxSfx key={`whoosh-${i}`} name="whoosh" atFrame={o.from - 8} volume={0.4} />
      ))}
      <VoxSfx name="whoosh" atFrame={outroStart - 8} volume={0.4} />
      <CreditCardV />
    </AbsoluteFill>
  );
};
