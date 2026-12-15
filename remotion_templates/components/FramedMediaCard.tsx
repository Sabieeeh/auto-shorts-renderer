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
import { FramedMediaCardProps } from '../types/timeline';

export const FramedMediaCard: React.FC<FramedMediaCardProps> = ({
  mediaSrc = '',
  isVideo = false,
  locationTag = 'BADUY DALAM • BANTEN',
  caption = 'Suasana alami perkampungan adat yang tetap terjaga tanpa listrik dan kendaraan bermotor',
  zoomDirection = 'in',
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

  // Parallax 2.5D: media di dalam bingkai membesar, latar belakang bergerak berlawanan
  const innerScale =
    zoomDirection === 'in'
      ? interpolate(frame, [0, durationInFrames], [1.0, 1.12], {
          extrapolateRight: 'clamp',
        })
      : interpolate(frame, [0, durationInFrames], [1.12, 1.0], {
          extrapolateRight: 'clamp',
        });

  const bgScale =
    zoomDirection === 'in'
      ? interpolate(frame, [0, durationInFrames], [1.18, 1.08], {
          extrapolateRight: 'clamp',
        })
      : interpolate(frame, [0, durationInFrames], [1.08, 1.18], {
          extrapolateRight: 'clamp',
        });

  const resolvedSrc =
    mediaSrc && (mediaSrc.startsWith('http') ? mediaSrc : staticFile(mediaSrc));

  const cardTranslateY = interpolate(enterProgress, [0, 1], [36, 0]);

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16', overflow: 'hidden' }}>
      {/* Latar Belakang Parallax Heavy Blur */}
      {resolvedSrc ? (
        <AbsoluteFill
          style={{
            transform: `scale(${bgScale})`,
            filter: 'brightness(0.32) blur(18px)',
          }}
        >
          {isVideo ? (
            <OffthreadVideo
              src={resolvedSrc}
              style={{ width: '100%', height: '100%', objectFit: 'cover' }}
              muted
            />
          ) : (
            <Img
              src={resolvedSrc}
              style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            />
          )}
        </AbsoluteFill>
      ) : (
        <AbsoluteFill
          style={{
            background: 'radial-gradient(circle at 50% 35%, #1E293B 0%, #090D16 80%)',
          }}
        />
      )}

      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 2}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.22} />
        </Sequence>
      )}

      {/* Kartu Bingkai Utama di Safe-Zone Tengah */}
      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          paddingLeft: 56,
          paddingRight: 104,
          paddingBottom: 160,
          opacity: enterProgress * exitOpacity,
        }}
      >
        <div
          style={{
            width: '100%',
            transform: `translateY(${cardTranslateY}px)`,
            backgroundColor: 'rgba(15, 23, 42, 0.88)',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            borderRadius: 22,
            overflow: 'hidden',
            boxShadow: '0 28px 70px rgba(0, 0, 0, 0.65)',
          }}
        >
          {/* Area Foto / Video 16:9 di Dalam Bingkai */}
          <div
            style={{
              position: 'relative',
              width: '100%',
              height: 520,
              overflow: 'hidden',
              backgroundColor: '#1E293B',
            }}
          >
            {resolvedSrc ? (
              isVideo ? (
                <OffthreadVideo
                  src={resolvedSrc}
                  style={{
                    width: '100%',
                    height: '100%',
                    objectFit: 'cover',
                    transform: `scale(${innerScale})`,
                  }}
                  muted
                />
              ) : (
                <Img
                  src={resolvedSrc}
                  style={{
                    width: '100%',
                    height: '100%',
                    objectFit: 'cover',
                    transform: `scale(${innerScale})`,
                  }}
                />
              )
            ) : (
              <div
                style={{
                  width: '100%',
                  height: '100%',
                  display: 'flex',
                  justifyContent: 'center',
                  alignItems: 'center',
                  color: '#64748B',
                  fontFamily: 'Inter, system-ui, sans-serif',
                  fontSize: 24,
                  fontWeight: 600,
                }}
              >
                [Pratinjau Bingkai Foto / B-Roll 2.5D]
              </div>
            )}

            {locationTag && (
              <div
                style={{
                  position: 'absolute',
                  top: 20,
                  left: 20,
                  backgroundColor: 'rgba(9, 13, 22, 0.80)',
                  borderLeft: `4px solid ${accentColor}`,
                  padding: '8px 14px',
                  borderRadius: 8,
                  fontFamily: 'Inter, system-ui, sans-serif',
                  fontSize: 18,
                  fontWeight: 800,
                  letterSpacing: 1.5,
                  color: '#F8FAFC',
                }}
              >
                {locationTag}
              </div>
            )}
          </div>

          {/* Keterangan di Bagian Bawah Bingkai */}
          <div style={{ padding: '26px 30px' }}>
            <div
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 28,
                fontWeight: 600,
                lineHeight: 1.38,
                color: '#F1F5F9',
              }}
            >
              {caption}
            </div>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
