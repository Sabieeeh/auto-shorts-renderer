import React from 'react';
import { Img, staticFile } from 'remotion';
import { useStepped } from './useStepped';

type Props = {
  src: string;
  corner?: 'tl' | 'tr' | 'bl' | 'br';
  isShort?: boolean;
  delayFrames?: number;
  size?: number;
  opacity?: number;
  style?: React.CSSProperties;
};

export const VoxIllustration: React.FC<Props> = ({
  src, corner = 'tr', isShort = false, delayFrames = 12, size, opacity = 0.95, style,
}) => {
  const a = useStepped(delayFrames, 12);
  const sz = size ?? (isShort ? 170 : 110);
  const m = isShort ? 30 : 15;
  const pos: React.CSSProperties = {};
  if (corner === 'tl') { pos.top = m; pos.left = m; }
  else if (corner === 'tr') { pos.top = m; pos.right = m; }
  else if (corner === 'bl') { pos.bottom = m; pos.left = m; }
  else { pos.bottom = m; pos.right = m; }
  const file = src.endsWith('.svg') ? src : `${src}.svg`;
  return (
    <div style={{
      position: 'absolute', ...pos,
      width: sz, height: sz,
      backgroundColor: '#e8e0cc',
      border: '4px solid #1a1410',
      boxShadow: '5px 5px 0 #1a1410',
      opacity: a * opacity,
      transform: `rotate(${corner === 'tl' ? -3 : 3}deg) scale(${0.9 + a * 0.1})`,
      filter: 'url(#vox-boil)',
      ...style,
    }}>
      <Img src={staticFile(`images/illustrations/${file}`)} style={{ width: '100%', height: '100%', display: 'block' }} />
    </div>
  );
};
