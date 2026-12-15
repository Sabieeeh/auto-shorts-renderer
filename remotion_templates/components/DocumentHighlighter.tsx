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
import { DocumentHighlighterProps } from '../types/timeline';

export const DocumentHighlighter: React.FC<DocumentHighlighterProps> = ({
  sourceTitle = 'PIKUKUH ADAT BADUY DALAM',
  dateLabel = 'ATURAN TURUN-TEMURUN',
  excerptBefore = 'Dalam prinsip hidup masyarakat Kanekes ditegaskan bahwa ',
  highlightedText = 'gunung teu meunang dilebur, lebak teu meunang diruksak',
  excerptAfter = ' sebagai benteng utama menjaga keseimbangan alam.',
  accentColor = '#F59E0B',
  bgVideoSrc,
  sfx,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const enterProgress = interpolate(frame, [0, 16], [0, 1], {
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

  // Sapuan stabilo emas dimulai di frame ke-14 dan selesai di frame ke-36
  const highlightSweep = interpolate(frame, [14, 36], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });

  const cardScale = interpolate(enterProgress, [0, 1], [0.94, 1]);
  const cardRotate = interpolate(enterProgress, [0, 1], [-1.5, -0.5]);

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16', overflow: 'hidden' }}>
      {bgVideoSrc ? (
        <AbsoluteFill
          style={{
            filter: 'brightness(0.35) contrast(1.1) blur(8px)',
            transform: 'scale(1.06)',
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
            background: 'radial-gradient(circle at 70% 20%, #1E293B 0%, #090D16 80%)',
          }}
        />
      )}

      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 12}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.25} />
        </Sequence>
      )}

      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          paddingLeft: 60,
          paddingRight: 108,
          paddingBottom: 150,
          opacity: enterProgress * exitOpacity,
        }}
      >
        {/* Kartu Kertas Dokumen Editorial */}
        <div
          style={{
            width: '100%',
            backgroundColor: '#F8FAFC',
            color: '#0F172A',
            borderRadius: 18,
            padding: '42px 38px',
            transform: `scale(${cardScale}) rotate(${cardRotate}deg)`,
            boxShadow: '0 28px 70px rgba(0, 0, 0, 0.65)',
            borderTop: `8px solid ${accentColor}`,
          }}
        >
          {/* Header Sumber Dokumen */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              borderBottom: '2px solid #E2E8F0',
              paddingBottom: 16,
              marginBottom: 24,
            }}
          >
            <span
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 20,
                fontWeight: 800,
                letterSpacing: 1.5,
                color: '#334155',
                textTransform: 'uppercase',
              }}
            >
              {sourceTitle}
            </span>
            {dateLabel && (
              <span
                style={{
                  fontFamily: 'Inter, system-ui, sans-serif',
                  fontSize: 17,
                  fontWeight: 700,
                  color: '#64748B',
                  backgroundColor: '#E2E8F0',
                  padding: '4px 10px',
                  borderRadius: 6,
                }}
              >
                {dateLabel}
              </span>
            )}
          </div>

          {/* Isi Teks dengan Sapuan Stabilo */}
          <div
            style={{
              fontFamily: 'Georgia, serif',
              fontSize: 34,
              lineHeight: 1.55,
              color: '#1E293B',
            }}
          >
            <span>{excerptBefore}</span>
            <span
              style={{
                fontWeight: 700,
                color: '#090D16',
                padding: '2px 8px',
                borderRadius: 6,
                backgroundImage: `linear-gradient(90deg, ${accentColor} 0%, ${accentColor} 100%)`,
                backgroundSize: `${highlightSweep}% 100%`,
                backgroundRepeat: 'no-repeat',
                boxDecorationBreak: 'clone',
                WebkitBoxDecorationBreak: 'clone',
              }}
            >
              {highlightedText}
            </span>
            {excerptAfter && <span>{excerptAfter}</span>}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
