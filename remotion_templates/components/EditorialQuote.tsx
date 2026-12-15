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
import { EditorialQuoteProps } from '../types/timeline';

export const EditorialQuote: React.FC<EditorialQuoteProps> = ({
  quote = 'Alam bukan warisan dari leluhur, melainkan titipan yang harus dijaga utuh untuk anak cucu.',
  author = 'Filosofi Pikukuh',
  role = 'Masyarakat Adat Kanekes, Baduy',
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

  const translateY = interpolate(enterProgress, [0, 1], [32, 0]);
  const bgScale = interpolate(frame, [0, durationInFrames], [1.0, 1.06], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16', overflow: 'hidden' }}>
      {bgVideoSrc ? (
        <AbsoluteFill
          style={{
            transform: `scale(${bgScale})`,
            filter: 'brightness(0.42) contrast(1.12) blur(6px)',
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
            background: 'radial-gradient(circle at 50% 40%, #1E293B 0%, #090D16 80%)',
          }}
        />
      )}

      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 2}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.24} />
        </Sequence>
      )}

      <AbsoluteFill
        style={{
          justifyContent: 'center',
          alignItems: 'center',
          paddingLeft: 64,
          paddingRight: 110,
          paddingBottom: 150,
          opacity: enterProgress * exitOpacity,
        }}
      >
        <div
          style={{
            width: '100%',
            transform: `translateY(${translateY}px)`,
            backgroundColor: 'rgba(15, 23, 42, 0.82)',
            backdropFilter: 'blur(16px)',
            WebkitBackdropFilter: 'blur(16px)',
            border: '1px solid rgba(255, 255, 255, 0.12)',
            borderRadius: 20,
            padding: '44px 40px',
            boxShadow: '0 24px 60px rgba(0, 0, 0, 0.55)',
          }}
        >
          {/* Tanda Kutip Besar */}
          <div
            style={{
              fontFamily: 'Georgia, serif',
              fontSize: 96,
              lineHeight: 0.7,
              color: accentColor,
              marginBottom: 18,
            }}
          >
            “
          </div>

          {/* Teks Kutipan */}
          <div
            style={{
              fontFamily: 'Georgia, serif',
              fontSize: 38,
              fontStyle: 'italic',
              lineHeight: 1.45,
              color: '#F8FAFC',
              marginBottom: 28,
            }}
          >
            {quote}
          </div>

          {/* Identitas Penutur */}
          <div
            style={{
              borderLeft: `4px solid ${accentColor}`,
              paddingLeft: 16,
            }}
          >
            <div
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 26,
                fontWeight: 800,
                color: '#FFFFFF',
              }}
            >
              {author}
            </div>
            {role && (
              <div
                style={{
                  fontFamily: 'Inter, system-ui, sans-serif',
                  fontSize: 20,
                  color: '#94A3B8',
                  marginTop: 4,
                }}
              >
                {role}
              </div>
            )}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
