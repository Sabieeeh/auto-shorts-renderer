import React from 'react';
import {
  AbsoluteFill,
  Audio,
  interpolate,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { FastCutBurstProps } from '../types/timeline';

export const FastCutBurst: React.FC<FastCutBurstProps> = ({
  klipList = [],
  intervalSec = 0.5,
  overlayTag = 'DOKUMENTASI LAPANGAN',
  accentColor = '#F59E0B',
  sfx,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const framesPerClip = Math.max(6, Math.round(fps * intervalSec));
  const totalClips = klipList.length;

  const exitOpacity = interpolate(
    frame,
    [durationInFrames - 6, durationInFrames],
    [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  // Tentukan klip mana yang aktif pada frame saat ini
  const clipSlotIndex = Math.floor(frame / framesPerClip);
  const localFrame = frame % framesPerClip;
  const activeClip =
    totalClips > 0 ? klipList[clipSlotIndex % totalClips] : undefined;

  // Bergantian zoom-in (slot genap) dan zoom-out (slot ganjil)
  const isZoomIn = clipSlotIndex % 2 === 0;
  const scale = isZoomIn
    ? interpolate(localFrame, [0, framesPerClip], [1.0, 1.12], {
        extrapolateRight: 'clamp',
      })
    : interpolate(localFrame, [0, framesPerClip], [1.12, 1.0], {
        extrapolateRight: 'clamp',
      });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#090D16',
        overflow: 'hidden',
        opacity: exitOpacity,
      }}
    >
      {activeClip ? (
        <AbsoluteFill
          style={{
            transform: `scale(${scale})`,
            filter: 'contrast(1.10) saturate(1.08)',
          }}
        >
          <OffthreadVideo
            src={activeClip.startsWith('http') ? activeClip : staticFile(activeClip)}
            style={{ width: '100%', height: '100%', objectFit: 'cover' }}
            muted
          />
        </AbsoluteFill>
      ) : (
        /* Cadangan visual ritmis jika belum ada klip B-roll dimasukkan */
        <AbsoluteFill
          style={{
            transform: `scale(${scale})`,
            background: isZoomIn
              ? 'radial-gradient(circle at 35% 35%, #334155 0%, #090D16 80%)'
              : 'radial-gradient(circle at 65% 65%, #1E293B 0%, #090D16 80%)',
          }}
        />
      )}

      {/* Vignette Sinematik */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(circle at center, transparent 45%, rgba(0, 0, 0, 0.72) 100%)',
        }}
      />

      {sfx?.file && (
        <Sequence from={sfx.delayFrames ?? 0}>
          <Audio src={staticFile(sfx.file)} volume={sfx.volume ?? 0.24} />
        </Sequence>
      )}

      {/* Tag Kecil di Pojok Kiri Atas */}
      {overlayTag && (
        <div
          style={{
            position: 'absolute',
            top: 96,
            left: 56,
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            backgroundColor: 'rgba(9, 13, 22, 0.72)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.14)',
            padding: '10px 18px',
            borderRadius: 10,
          }}
        >
          <div
            style={{
              width: 10,
              height: 10,
              borderRadius: '50%',
              backgroundColor: accentColor,
            }}
          />
          <span
            style={{
              fontFamily: 'Inter, system-ui, sans-serif',
              fontSize: 20,
              fontWeight: 700,
              letterSpacing: 2,
              color: '#F8FAFC',
              textTransform: 'uppercase',
            }}
          >
            {overlayTag}
          </span>
        </div>
      )}
    </AbsoluteFill>
  );
};
