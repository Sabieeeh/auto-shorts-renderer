import React from 'react';
import { AbsoluteFill } from 'remotion';
import { VOX } from './theme';

export const VoxPaper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{
    backgroundColor: VOX.paper,
    fontFamily: VOX.fontMono,
    overflow: 'hidden',
  }}>
    <AbsoluteFill style={{
      backgroundImage:
        'radial-gradient(circle at 20% 30%, rgba(0,0,0,0.035) 0%, transparent 55%), radial-gradient(circle at 80% 75%, rgba(0,0,0,0.025) 0%, transparent 45%)',
      pointerEvents: 'none',
    }} />
    {children}
  </AbsoluteFill>
);
