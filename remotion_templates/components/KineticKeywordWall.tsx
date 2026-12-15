import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { KineticKeywordWallProps } from '../types/timeline';

export const KineticKeywordWall: React.FC<KineticKeywordWallProps> = ({
  keywords = ['BUKAN TERTINGGAL', 'TAPI MENJAGA', 'KESEIMBANGAN'],
  subtext = 'Filosofi hidup yang bertahan ratusan tahun',
  accentColor = '#F59E0B',
  sfx,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const exitOpacity = interpolate(
    frame,
    [durationInFrames - 6, durationInFrames],
    [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#070A12',
        overflow: 'hidden',
        opacity: exitOpacity,
      }}
    >
      {/* Latar Grid Teknis Tipis */}
      <AbsoluteFill
        style={{
          backgroundImage:
            'linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px)',
          backgroundSize: '64px 64px',
        }}
      />

      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 0}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.28} />
        </Sequence>
      )}

      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'flex-start',
          paddingLeft: 64,
          paddingRight: 110,
          paddingBottom: 150,
          gap: 18,
        }}
      >
        {keywords.slice(0, 4).map((word, idx) => {
          const delay = idx * 12;
          const progress = interpolate(frame, [delay, delay + 14], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          });

          const isLast = idx === keywords.slice(0, 4).length - 1;
          const slideX = interpolate(progress, [0, 1], [-48, 0]);
          const scale = interpolate(progress, [0, 1], [1.14, 1]);

          return (
            <div
              key={`${word}-${idx}`}
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: isLast ? 76 : 62,
                fontWeight: 900,
                lineHeight: 1.05,
                letterSpacing: -1.5,
                color: isLast ? accentColor : '#F8FAFC',
                opacity: progress,
                transform: `translateX(${slideX}px) scale(${scale})`,
                transformOrigin: 'left center',
                textShadow: isLast
                  ? '0 10px 30px rgba(245, 158, 11, 0.35)'
                  : '0 6px 20px rgba(0, 0, 0, 0.7)',
              }}
            >
              {word}
            </div>
          );
        })}

        {subtext && (
          <div
            style={{
              marginTop: 20,
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 26,
              fontWeight: 500,
              color: '#94A3B8',
              borderLeft: `4px solid ${accentColor}`,
              paddingLeft: 16,
              opacity: interpolate(frame, [24, 38], [0, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              }),
            }}
          >
            {subtext}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
