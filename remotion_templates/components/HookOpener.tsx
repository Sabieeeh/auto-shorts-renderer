import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { HookOpenerProps } from '../types/timeline';

export const HookOpener: React.FC<HookOpenerProps> = ({
  badge = 'FAKTA TERSEMBUNYI',
  headline = 'Kenapa Masyarakat Baduy Tidak Panik Saat Harga Melonjak?',
  subheadline = 'Rahasia kemandirian pangan di pedalaman Banten',
  bgVideoSrc,
  accentColor = '#F59E0B',
  sfx,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const bgScale = interpolate(frame, [0, 15, durationInFrames], [1.18, 1.04, 1.0], {
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const titleProgress = interpolate(frame, [2, 18], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const exitOpacity = interpolate(
    frame,
    [durationInFrames - 6, durationInFrames],
    [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  const translateY = interpolate(titleProgress, [0, 1], [48, 0]);
  const blurAmount = interpolate(titleProgress, [0, 0.7, 1], [10, 2, 0]);

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16', overflow: 'hidden' }}>
      {bgVideoSrc ? (
        <AbsoluteFill
          style={{
            transform: `scale(${bgScale})`,
            filter: 'brightness(0.55) contrast(1.15)',
          }}
        >
          <OffthreadVideo
            src={bgVideoSrc.startsWith('http') ? bgVideoSrc : staticFile(bgVideoSrc)}
            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            muted
          />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill
          style={{
            background: 'radial-gradient(circle at 50% 30%, #1E293B 0%, #090D16 80%)',
          }}
        />
      )}

      <AbsoluteFill
        style={{
          background:
            'linear-gradient(180deg, rgba(9,13,22,0.35) 0%, rgba(9,13,22,0.75) 55%, rgba(9,13,22,0.92) 100%)',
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
          paddingBottom: 160,
          opacity: titleProgress * exitOpacity,
          transform: `translateY(${translateY}px)`,
          filter: `blur(${blurAmount}px)`,
        }}
      >
        <div
          style={{
            backgroundColor: accentColor,
            color: '#090D16',
            fontFamily: 'Inter, system-ui, sans-serif',
            fontSize: 22,
            fontWeight: 900,
            letterSpacing: 2.5,
            padding: '8px 18px',
            borderRadius: 8,
            marginBottom: 22,
            textTransform: 'uppercase',
          }}
        >
          {badge}
        </div>

        <div
          style={{
            fontFamily: 'Inter, system-ui, sans-serif',
            fontSize: 60,
            fontWeight: 900,
            lineHeight: 1.15,
            color: '#FFFFFF',
            textShadow: '0 8px 30px rgba(0,0,0,0.75)',
            marginBottom: subheadline ? 20 : 0,
          }}
        >
          {headline}
        </div>

        {subheadline && (
          <div
            style={{
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 30,
              fontWeight: 500,
              lineHeight: 1.35,
              color: '#CBD5E1',
              borderLeft: `4px solid ${accentColor}`,
              paddingLeft: 18,
            }}
          >
            {subheadline}
          </div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
