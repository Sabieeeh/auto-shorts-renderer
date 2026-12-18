import React from 'react';
import { Composition } from 'remotion';
import longScenes from './data/longScenes.json';
import { VoxHello } from './scenes/VoxHello';
import { VoxDemo } from './scenes/VoxDemo';
import { VoxFull, TOTAL_LEN as FULL_TOTAL } from './scenes/VoxFull';
import { VoxShort, TOTAL_LEN as SHORT_TOTAL } from './scenes/VoxShort';
import { VoxLong, SCENE_LEN as LONG_SCENE_LEN } from './scenes/VoxLong';
import { VoxLongShort } from './scenes/VoxLongShort';
import { VoxImageDemo } from './scenes/VoxImageDemo';
import { VoxFootageDemo } from './scenes/VoxFootageDemo';
import { VoxBaduy, BADUY_TOTAL_LEN } from './scenes/VoxBaduy';
import { VoxBaduyShort, BADUY_SHORT_TOTAL_LEN } from './scenes/VoxBaduyShort';
import { VoxBaduyFootageDemo, BADUY_FOOTAGE_DEMO_TOTAL } from './scenes/VoxBaduyFootageDemo';
import { INTRO_LEN } from './scenes/IntroBumper';
import { OUTRO_LEN } from './scenes/OutroSting';

export const RemotionRoot: React.FC = () => {
  const longTotal = INTRO_LEN + longScenes.length * LONG_SCENE_LEN + OUTRO_LEN;
  return (
    <>
      <Composition id="VoxHello" component={VoxHello} durationInFrames={150} fps={30} width={1920} height={1080} />
      <Composition id="VoxDemo" component={VoxDemo} durationInFrames={240} fps={30} width={1920} height={1080} />
      <Composition id="VoxFull" component={VoxFull} durationInFrames={FULL_TOTAL} fps={30} width={1920} height={1080} />
      <Composition id="VoxShort" component={VoxShort} durationInFrames={SHORT_TOTAL} fps={30} width={1080} height={1920} />
      <Composition id="VoxLong" component={VoxLong} durationInFrames={longTotal} fps={30} width={1920} height={1080} />
      <Composition id="VoxLongShort" component={VoxLongShort} durationInFrames={longTotal} fps={30} width={1080} height={1920} />
      <Composition id="VoxImageDemo" component={VoxImageDemo} durationInFrames={300} fps={30} width={1920} height={1080} />
      <Composition id="VoxFootageDemo" component={VoxFootageDemo} durationInFrames={240} fps={30} width={1920} height={1080} />
      <Composition id="VoxBaduy" component={VoxBaduy} durationInFrames={BADUY_TOTAL_LEN} fps={30} width={1920} height={1080} />
      <Composition id="VoxBaduyShort" component={VoxBaduyShort} durationInFrames={BADUY_SHORT_TOTAL_LEN} fps={30} width={1080} height={1920} />
      <Composition id="VoxBaduyFootageDemo" component={VoxBaduyFootageDemo} durationInFrames={BADUY_FOOTAGE_DEMO_TOTAL} fps={30} width={1920} height={1080} />
    </>
  );
};
