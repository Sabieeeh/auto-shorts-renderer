import React from 'react';
import { VOX } from './theme';
import { VoxSfx } from './VoxSfx';

type Props = {
  children: React.ReactNode;
  x?: number;
  y?: number;
  rotate?: number;
  boil?: boolean;
  sfx?: 'tick' | 'thud' | 'none';
  sfxAt?: number;
  style?: React.CSSProperties;
};

export const VoxCard: React.FC<Props> = ({
  children,
  x = 260,
  y = 340,
  rotate = -2,
  boil = true,
  sfx = 'tick',
  sfxAt = 0,
  style,
}) => (
  <>
    {sfx !== 'none' && (
      <VoxSfx name={sfx} atFrame={sfxAt} volume={sfx === 'thud' ? 0.7 : 0.55} />
    )}
    <div
      style={{
        position: 'absolute',
        top: y,
        left: x,
        padding: '40px 60px',
        backgroundColor: VOX.paper,
        border: `6px solid ${VOX.ink}`,
        boxShadow: `12px 12px 0 ${VOX.ink}`,
        color: VOX.ink,
        transform: `rotate(${rotate}deg)`,
        filter: boil ? 'url(#vox-boil)' : undefined,
        ...style,
      }}
    >
      {children}
    </div>
  </>
);
