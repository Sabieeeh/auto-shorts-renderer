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
import { SoftProductSpotlightProps } from '../types/timeline';

export const SoftProductSpotlight: React.FC<SoftProductSpotlightProps> = ({
  badge = 'REKOMENDASI PILIHAN',
  productName = 'Madu Hutan Asli Pedalaman Baduy',
  benefitLine = 'Dipanen langsung dari hutan lebah liar tanpa campuran pemanis buatan',
  ctaHint = 'Cek detailnya di tautan keranjang kiri bawah',
  productImageSrc,
  accentColor = '#F59E0B',
  bgVideoSrc,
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

  const cardTranslateY = interpolate(enterProgress, [0, 1], [40, 0]);
  const resolvedProductImg =
    productImageSrc &&
    (productImageSrc.startsWith('http')
      ? productImageSrc
      : staticFile(productImageSrc));

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16', overflow: 'hidden' }}>
      {bgVideoSrc ? (
        <AbsoluteFill
          style={{
            filter: 'brightness(0.45) contrast(1.1) blur(5px)',
            transform: 'scale(1.05)',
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
            background: 'radial-gradient(circle at 40% 30%, #1E293B 0%, #090D16 80%)',
          }}
        />
      )}

      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 2}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.22} />
        </Sequence>
      )}

      {/* Kartu Produk di Area Aman Tengah-Bawah (di atas keranjang kiri bawah) */}
      <AbsoluteFill
        style={{
          justifyContent: 'flex-end',
          alignItems: 'flex-start',
          paddingLeft: 56,
          paddingRight: 110,
          paddingBottom: 380, // Safe-zone di atas keranjang kuning & subtitle Whisper
          opacity: enterProgress * exitOpacity,
        }}
      >
        <div
          style={{
            width: '100%',
            transform: `translateY(${cardTranslateY}px)`,
            backgroundColor: 'rgba(15, 23, 42, 0.88)',
            backdropFilter: 'blur(16px)',
            WebkitBackdropFilter: 'blur(16px)',
            border: `1.5px solid ${accentColor}`,
            borderRadius: 20,
            padding: '28px 30px',
            boxShadow: '0 24px 60px rgba(0, 0, 0, 0.65)',
            display: 'flex',
            alignItems: 'center',
            gap: 24,
          }}
        >
          {resolvedProductImg && (
            <div
              style={{
                width: 120,
                height: 120,
                borderRadius: 14,
                overflow: 'hidden',
                flexShrink: 0,
                backgroundColor: '#1E293B',
              }}
            >
              <Img
                src={resolvedProductImg}
                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
              />
            </div>
          )}

          <div style={{ flex: 1 }}>
            <div
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 17,
                fontWeight: 800,
                letterSpacing: 2,
                color: accentColor,
                marginBottom: 8,
              }}
            >
              {badge}
            </div>
            <div
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 30,
                fontWeight: 800,
                color: '#FFFFFF',
                lineHeight: 1.2,
                marginBottom: 8,
              }}
            >
              {productName}
            </div>
            <div
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 21,
                color: '#CBD5E1',
                lineHeight: 1.35,
                marginBottom: ctaHint ? 10 : 0,
              }}
            >
              {benefitLine}
            </div>
            {ctaHint && (
              <div
                style={{
                  fontFamily: 'Inter, system-ui, sans-serif',
                  fontSize: 18,
                  fontWeight: 700,
                  color: accentColor,
                }}
              >
                ↙ {ctaHint}
              </div>
            )}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
