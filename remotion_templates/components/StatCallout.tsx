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
import { StatCalloutProps } from '../types/timeline';

export const StatCallout: React.FC<StatCalloutProps> = ({
  kicker = 'DATA & FAKTA',
  targetNumber = 65,
  prefix = '',
  suffix = ' Kampung',
  headline = 'Wilayah Adat Baduy Luar yang Terbuka untuk Kunjungan Edukasi Budaya',
  sourceNote = 'Catatan Lapangan • Pegunungan Kendeng, Lebak',
  accentColor = '#F59E0B',
  bgVideoSrc,
  sfx,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const enterProgress = interpolate(frame, [0, 18], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const exitProgress = interpolate(
    frame,
    [durationInFrames - 6, durationInFrames],
    [1, 0],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.in(Easing.cubic),
    }
  );

  const masterOpacity = Math.min(enterProgress, exitProgress);

  const countProgress = interpolate(frame, [4, Math.round(fps * 1.1)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const currentNumber = Math.round(targetNumber * countProgress);
  const formattedNumber = currentNumber.toLocaleString('id-ID');

  const cardTranslateY = interpolate(enterProgress, [0, 1], [36, 0]);
  const lineScaleX = interpolate(frame, [6, 24], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const bgScale = interpolate(frame, [0, durationInFrames], [1, 1.07], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16', overflow: 'hidden' }}>
      {bgVideoSrc ? (
        <AbsoluteFill
          style={{
            transform: `scale(${bgScale})`,
            filter: 'brightness(0.45) contrast(1.12) blur(6px)',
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
            background:
              'radial-gradient(circle at 30% 25%, #1E293B 0%, #090D16 75%)',
          }}
        />
      )}

      <AbsoluteFill
        style={{
          background:
            'radial-gradient(circle at center, transparent 35%, rgba(0, 0, 0, 0.78) 100%)',
        }}
      />

      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 2}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.25} />
        </Sequence>
      )}

      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          paddingLeft: 64,
          paddingRight: 110,
          paddingBottom: 150,
          opacity: masterOpacity,
        }}
      >
        <div
          style={{
            width: '100%',
            transform: `translateY(${cardTranslateY}px)`,
            backgroundColor: 'rgba(15, 23, 42, 0.80)',
            backdropFilter: 'blur(16px)',
            WebkitBackdropFilter: 'blur(16px)',
            border: '1px solid rgba(255, 255, 255, 0.12)',
            borderLeft: `6px solid ${accentColor}`,
            borderRadius: 20,
            padding: '44px 40px',
            boxShadow: '0 24px 60px rgba(0, 0, 0, 0.55)',
          }}
        >
          <div
            style={{
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 22,
              fontWeight: 700,
              letterSpacing: 3,
              color: accentColor,
              textTransform: 'uppercase',
              marginBottom: 14,
            }}
          >
            {kicker}
          </div>

          <div
            style={{
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 84,
              fontWeight: 800,
              lineHeight: 1.05,
              color: '#F8FAFC',
              letterSpacing: -2,
              marginBottom: 20,
            }}
          >
            {prefix}
            {formattedNumber}
            <span style={{ fontSize: 44, fontWeight: 700, color: accentColor }}>
              {suffix}
            </span>
          </div>

          <div
            style={{
              height: 3,
              width: '100%',
              backgroundColor: 'rgba(255, 255, 255, 0.16)',
              marginBottom: 22,
              transformOrigin: 'left center',
              transform: `scaleX(${lineScaleX})`,
            }}
          />

          <div
            style={{
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 34,
              fontWeight: 600,
              lineHeight: 1.35,
              color: '#E2E8F0',
              marginBottom: sourceNote ? 20 : 0,
            }}
          >
            {headline}
          </div>

          {sourceNote && (
            <div
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 20,
                fontWeight: 500,
                color: '#94A3B8',
              }}
            >
              {sourceNote}
            </div>
          )}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
