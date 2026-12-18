import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile } from 'remotion';
import { VOX } from '../vox/theme';
import { VoxPaper } from '../vox/VoxPaper';
import { VoxBoil } from '../vox/VoxBoil';
import { VoxSfx } from '../vox/VoxSfx';
import { VoxCard } from '../vox/VoxCard';
import { useStepped } from '../vox/useStepped';
import { IntroBumper, INTRO_LEN } from './IntroBumper';
import { OutroSting, OUTRO_LEN } from './OutroSting';

const SCENE_LEN = 180;
export const TOTAL_LEN = INTRO_LEN + SCENE_LEN * 4 + OUTRO_LEN;

const HookV: React.FC = () => {
  const a = useStepped(0, 15);
  const b = useStepped(55, 15);
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/hook.mp3')} />
      <VoxCard x={140} y={440} rotate={-3} sfx="thud" sfxAt={0} style={{ opacity: a, padding: '60px 70px' }}>
        <div style={{ fontSize: 160, fontWeight: 900, lineHeight: 1 }}>THE MAP</div>
      </VoxCard>
      <VoxCard x={120} y={880} rotate={2} sfx="thud" sfxAt={55} style={{ opacity: b, padding: '60px 70px' }}>
        <div style={{ fontSize: 160, fontWeight: 900, lineHeight: 1 }}>
          IS <span style={{ color: VOX.accent }}>WRONG</span>
        </div>
      </VoxCard>
    </AbsoluteFill>
  );
};

const DataV: React.FC = () => {
  const a = useStepped(0, 15);
  const b = useStepped(45, 20);
  const bY = (1 - b) * 30;
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/data.mp3')} />
      <VoxCard x={120} y={320} rotate={-2} sfx="tick" sfxAt={0} style={{ opacity: a, padding: '40px 50px' }}>
        <div style={{ fontSize: 76, fontWeight: 900, lineHeight: 1.1 }}>
          12 YEARS OF <span style={{ color: VOX.accent }}>DATA</span>
        </div>
      </VoxCard>
      <VoxCard
        x={120}
        y={760}
        rotate={3}
        sfx="thud"
        sfxAt={45}
        style={{ opacity: b, transform: `translateY(${bY}px) rotate(3deg)`, padding: '50px 60px' }}
      >
        <div style={{ fontSize: 140, fontWeight: 900, lineHeight: 1 }}>
          47% <span style={{ color: VOX.accent }}>→</span> 89%
        </div>
        <div style={{ fontSize: 40, marginTop: 18, color: VOX.inkSoft }}>
          trust in the mapping
        </div>
      </VoxCard>
    </AbsoluteFill>
  );
};

const MapV: React.FC = () => {
  const a = useStepped(0, 15);
  const b = useStepped(40, 15);
  const c = useStepped(90, 20);
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/map.mp3')} />
      <VoxCard x={140} y={260} rotate={-1} sfx="tick" sfxAt={0} style={{ opacity: a, padding: '40px 50px' }}>
        <div style={{ fontSize: 82, fontWeight: 900 }}>BUT THE NUMBERS</div>
      </VoxCard>
      <VoxCard x={140} y={620} rotate={2} sfx="tick" sfxAt={40} style={{ opacity: b, padding: '40px 50px' }}>
        <div style={{ fontSize: 90, fontWeight: 900 }}>
          <span style={{ color: VOX.accent }}>NEVER</span> MATCHED
        </div>
      </VoxCard>
      <VoxCard x={140} y={980} rotate={-2} sfx="thud" sfxAt={90} style={{ opacity: c, padding: '40px 50px' }}>
        <div style={{ fontSize: 120, fontWeight: 900 }}>THE GROUND</div>
      </VoxCard>
    </AbsoluteFill>
  );
};

const OutroV: React.FC = () => {
  const a = useStepped(0, 20);
  const b = useStepped(60, 20);
  return (
    <AbsoluteFill>
      <Audio src={staticFile('audio/outro.mp3')} />
      <VoxCard x={120} y={420} rotate={-2} sfx="thud" sfxAt={0} style={{ opacity: a, padding: '60px 70px' }}>
        <div style={{ fontSize: 120, fontWeight: 900, lineHeight: 1.1 }}>
          IT'S NEVER
          <br />
          ABOUT
          <br />
          <span style={{ color: VOX.accent }}>THE DATA</span>
        </div>
      </VoxCard>
      <VoxCard x={140} y={1180} rotate={1} sfx="tick" sfxAt={60} style={{ opacity: b, padding: '30px 50px' }}>
        <div style={{ fontSize: 40, fontWeight: 700 }}>next: who draws the lines?</div>
      </VoxCard>
    </AbsoluteFill>
  );
};

export const VoxShort: React.FC = () => {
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
        <HookV />
      </Sequence>
      <Sequence from={dataStart} durationInFrames={SCENE_LEN}>
        <DataV />
      </Sequence>
      <Sequence from={mapStart} durationInFrames={SCENE_LEN}>
        <MapV />
      </Sequence>
      <Sequence from={outroStart} durationInFrames={SCENE_LEN}>
        <OutroV />
      </Sequence>
      <Sequence from={stingStart} durationInFrames={OUTRO_LEN}>
        <OutroSting />
      </Sequence>
    </VoxPaper>
  );
};
