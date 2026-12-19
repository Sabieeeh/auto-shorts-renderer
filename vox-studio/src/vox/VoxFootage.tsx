import React from 'react';
import { OffthreadVideo, staticFile } from 'remotion';
import { VOX } from './theme';
import { VoxSfx } from './VoxSfx';

type Props = {
  src: string;
  x?: number;
  y?: number;
  width?: number;
  aspect?: number; // tinggi/lebar; default 16:9
  rotate?: number;
  caption?: string;
  sfx?: 'tick' | 'thud' | 'none';
  sfxAt?: number;
  startFrom?: number;
  muted?: boolean;
  playbackRate?: number;
  boil?: boolean;
  style?: React.CSSProperties;
};

export const VoxFootage: React.FC<Props> = ({
  src,
  x = 460,
  y = 100,
  width = 1000,
  aspect = 9 / 16,
  rotate = -2,
  caption,
  sfx = 'thud',
  sfxAt = 0,
  startFrom = 0,
  muted = true,
  playbackRate,
  boil = true,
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
        transform: `rotate(${rotate}deg)`,
        filter: boil ? 'url(#vox-boil)' : undefined,
        ...style,
      }}
    >
      <div
        style={{
          padding: 16,
          backgroundColor: VOX.paper,
          border: `6px solid ${VOX.ink}`,
          boxShadow: `12px 12px 0 ${VOX.ink}`,
        }}
      >
        <OffthreadVideo
          src={staticFile(`footage/${src}`)}
          startFrom={startFrom}
          muted={muted}
          playbackRate={playbackRate}
          style={{
            display: 'block',
            width,
            height: width * aspect,
            objectFit: 'cover',
          }}
        />
      </div>
      {caption && (
        <div
          style={{
            marginTop: 20,
            padding: '10px 20px',
            backgroundColor: VOX.ink,
            color: VOX.paper,
            fontSize: 28,
            fontWeight: 700,
            fontFamily: VOX.fontMono,
            display: 'inline-block',
            letterSpacing: '0.08em',
          }}
        >
          {caption}
        </div>
      )}
    </div>
  </>
);
