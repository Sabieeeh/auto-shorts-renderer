import React from 'react';
import { Composition } from 'remotion';
import { VoxHello } from './scenes/VoxHello';
import { VoxDemo } from './scenes/VoxDemo';
import { VoxFull, SCENE_LEN } from './scenes/VoxFull';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="VoxHello"
        component={VoxHello}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="VoxDemo"
        component={VoxDemo}
        durationInFrames={240}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="VoxFull"
        component={VoxFull}
        durationInFrames={SCENE_LEN * 4}
        fps={30}
        width={1920}
        height={1080}
      />
    </>
  );
};
