import React from 'react';
import { Composition } from 'remotion';
import { VoxHello } from './scenes/VoxHello';
import { VoxDemo } from './scenes/VoxDemo';
import { VoxFull, TOTAL_LEN as FULL_TOTAL } from './scenes/VoxFull';
import { VoxShort, TOTAL_LEN as SHORT_TOTAL } from './scenes/VoxShort';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition id="VoxHello" component={VoxHello} durationInFrames={150} fps={30} width={1920} height={1080} />
      <Composition id="VoxDemo" component={VoxDemo} durationInFrames={240} fps={30} width={1920} height={1080} />
      <Composition id="VoxFull" component={VoxFull} durationInFrames={FULL_TOTAL} fps={30} width={1920} height={1080} />
      <Composition id="VoxShort" component={VoxShort} durationInFrames={SHORT_TOTAL} fps={30} width={1080} height={1920} />
    </>
  );
};
