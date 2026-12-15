import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { SplitComparisonProps } from '../types/timeline';

export const SplitComparison: React.FC<SplitComparisonProps> = ({
  topLabel = 'KONDISI KOTA',
  topTitle = 'Panik Saat Pasokan Terganggu',
  topMediaSrc,
  bottomLabel = 'PRINSIP BADUY',
  bottomTitle = 'Lumbung Leuit Menjaga Ketahanan Pangan',
  bottomMediaSrc,
  accentColor = '#F59E0B',
  sfx,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const enterProgress = interpolate(frame, [0, 18], [0, 1], {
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

  const dividerScaleX = interpolate(frame, [6, 22], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const topSlideY = interpolate(enterProgress, [0, 1], [-40, 0]);
  const bottomSlideY = interpolate(enterProgress, [0, 1], [40, 0]);

  const renderPanelMedia = (src?: string, fallbackGradient?: string) => {
    if (!src) {
      return (
        <AbsoluteFill
          style={{
            background:
              fallbackGradient ||
              'linear-gradient(135deg, #1E293B 0%, #0F172A 100%)',
          }}
        />
      );
    }
    const resolved = src.startsWith('http') ? src : staticFile(src);
    const isVideo = /\.(mp4|mov|webm)$/i.test(src);
    return (
      <AbsoluteFill style={{ filter: 'brightness(0.45) contrast(1.12)' }}>
        {isVideo ? (
          <OffthreadVideo
            src={resolved}
            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            muted
          />
        ) : (
          <Img
            src={resolved}
            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
          />
        )}
      </AbsoluteFill>
    );
  };

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#090D16',
        overflow: 'hidden',
        opacity: enterProgress * exitOpacity,
      }}
    >
      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 2}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.25} />
        </Sequence>
      )}

      {/* PANEL ATAS */}
      <div
        style={{
          position: 'relative',
          width: '100%',
          height: '50%',
          overflow: 'hidden',
          transform: `translateY(${topSlideY}px)`,
        }}
      >
        {renderPanelMedia(
          topMediaSrc,
          'linear-gradient(180deg, #1E293B 0%, #090D16 100%)'
        )}
        <AbsoluteFill
          style={{
            justifyContent: 'flex-end',
            paddingLeft: 64,
            paddingRight: 110,
            paddingBottom: 44,
          }}
        >
          <div
            style={{
              alignSelf: 'flex-start',
              backgroundColor: 'rgba(239, 68, 68, 0.9)',
              color: '#FFFFFF',
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: 2,
              padding: '6px 14px',
              borderRadius: 6,
              marginBottom: 12,
            }}
          >
            {topLabel}
          </div>
          <div
            style={{
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 40,
              fontWeight: 800,
              lineHeight: 1.2,
              color: '#F8FAFC',
              textShadow: '0 4px 20px rgba(0,0,0,0.8)',
            }}
          >
            {topTitle}
          </div>
        </AbsoluteFill>
      </div>

      {/* GARIS PEMISAH EMAS */}
      <div
        style={{
          position: 'absolute',
          top: '50%',
          left: 0,
          right: 0,
          height: 6,
          backgroundColor: accentColor,
          boxShadow: `0 0 24px ${accentColor}`,
          transform: `translateY(-50%) scaleX(${dividerScaleX})`,
          zIndex: 10,
        }}
      />

      {/* PANEL BAWAH */}
      <div
        style={{
          position: 'relative',
          width: '100%',
          height: '50%',
          overflow: 'hidden',
          transform: `translateY(${bottomSlideY}px)`,
        }}
      >
        {renderPanelMedia(
          bottomMediaSrc,
          'linear-gradient(0deg, #0F172A 0%, #1E293B 100%)'
        )}
        <AbsoluteFill
          style={{
            justifyContent: 'flex-start',
            paddingLeft: 64,
            paddingRight: 110,
            paddingTop: 44,
          }}
        >
          <div
            style={{
              alignSelf: 'flex-start',
              backgroundColor: accentColor,
              color: '#090D16',
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 18,
              fontWeight: 900,
              letterSpacing: 2,
              padding: '6px 14px',
              borderRadius: 6,
              marginBottom: 12,
            }}
          >
            {bottomLabel}
          </div>
          <div
            style={{
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 40,
              fontWeight: 800,
              lineHeight: 1.2,
              color: '#FFFFFF',
              textShadow: '0 4px 20px rgba(0,0,0,0.8)',
            }}
          >
            {bottomTitle}
          </div>
        </AbsoluteFill>
      </div>
    </AbsoluteFill>
  );
};
