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
import { TimelineProgressionProps } from '../types/timeline';

export const TimelineProgression: React.FC<TimelineProgressionProps> = ({
  header = 'KRONOLOGI & TAHAPAN',
  steps = [
    {
      label: 'TAHAP 01',
      title: 'Masa Kawalu Tiga Bulan',
      detail: 'Wilayah Baduy Dalam ditutup total dari kunjungan luar untuk ritual penyucian',
    },
    {
      label: 'TAHAP 02',
      title: 'Ritual Ngalaksa',
      detail: 'Pembuatan laksa dari hasil panen padi huma sebagai wujud syukur',
    },
    {
      label: 'TAHAP 03',
      title: 'Tradisi Seba Baduy',
      detail: 'Ratusan warga berjalan kaki membawa hasil bumi menuju pusat pemerintahan',
    },
  ],
  accentColor = '#F59E0B',
  bgVideoSrc,
  sfx,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const enterProgress = interpolate(frame, [0, 15], [0, 1], {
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

  // Garis vertikal menggambar dari atas ke bawah sepanjang 65% durasi pertama
  const lineProgress = interpolate(
    frame,
    [8, Math.max(24, Math.round(durationInFrames * 0.65))],
    [0, 1],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.bezier(0.22, 1, 0.36, 1),
    }
  );

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16', overflow: 'hidden' }}>
      {bgVideoSrc ? (
        <AbsoluteFill
          style={{
            filter: 'brightness(0.38) contrast(1.1) blur(7px)',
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
            background: 'radial-gradient(circle at 25% 20%, #1E293B 0%, #090D16 80%)',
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
          paddingLeft: 64,
          paddingRight: 110,
          paddingBottom: 150,
          opacity: enterProgress * exitOpacity,
        }}
      >
        {/* Judul Seksi */}
        <div
          style={{
            fontFamily: 'Inter, system-ui, sans-serif',
            fontSize: 26,
            fontWeight: 800,
            letterSpacing: 3,
            color: accentColor,
            textTransform: 'uppercase',
            marginBottom: 36,
          }}
        >
          {header}
        </div>

        {/* Kontainer Garis & Node Tahapan */}
        <div style={{ position: 'relative', paddingLeft: 44 }}>
          {/* Garis Latar Abu Tipis */}
          <div
            style={{
              position: 'absolute',
              left: 13,
              top: 10,
              bottom: 10,
              width: 4,
              backgroundColor: 'rgba(255, 255, 255, 0.14)',
              borderRadius: 2,
            }}
          />

          {/* Garis Emas Beranimasi */}
          <div
            style={{
              position: 'absolute',
              left: 13,
              top: 10,
              bottom: 10,
              width: 4,
              backgroundColor: accentColor,
              borderRadius: 2,
              transformOrigin: 'top center',
              transform: `scaleY(${lineProgress})`,
            }}
          />

          {steps.slice(0, 4).map((step, idx) => {
            const stepDelay = 6 + idx * 14;
            const stepProgress = interpolate(frame, [stepDelay, stepDelay + 14], [0, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            });

            const slideX = interpolate(stepProgress, [0, 1], [28, 0]);

            return (
              <div
                key={`${step.label}-${idx}`}
                style={{
                  position: 'relative',
                  marginBottom: idx === steps.length - 1 ? 0 : 32,
                  opacity: stepProgress,
                  transform: `translateX(${slideX}px)`,
                }}
              >
                {/* Titik Node */}
                <div
                  style={{
                    position: 'absolute',
                    left: -40,
                    top: 6,
                    width: 22,
                    height: 22,
                    borderRadius: '50%',
                    backgroundColor: accentColor,
                    border: '4px solid #090D16',
                    boxShadow: `0 0 16px ${accentColor}`,
                  }}
                />

                <div
                  style={{
                    backgroundColor: 'rgba(15, 23, 42, 0.78)',
                    border: '1px solid rgba(255, 255, 255, 0.10)',
                    borderRadius: 14,
                    padding: '20px 24px',
                  }}
                >
                  <div
                    style={{
                      fontFamily: 'Inter, system-ui, sans-serif',
                      fontSize: 18,
                      fontWeight: 800,
                      letterSpacing: 2,
                      color: accentColor,
                      marginBottom: 6,
                    }}
                  >
                    {step.label}
                  </div>
                  <div
                    style={{
                      fontFamily: 'Inter, system-ui, sans-serif',
                      fontSize: 30,
                      fontWeight: 700,
                      color: '#F8FAFC',
                      lineHeight: 1.25,
                      marginBottom: step.detail ? 8 : 0,
                    }}
                  >
                    {step.title}
                  </div>
                  {step.detail && (
                    <div
                      style={{
                        fontFamily: 'Inter, system-ui, sans-serif',
                        fontSize: 22,
                        color: '#CBD5E1',
                        lineHeight: 1.35,
                      }}
                    >
                      {step.detail}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
