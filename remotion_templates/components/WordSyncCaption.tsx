import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { WordTimestamp } from '../types/timeline';

interface WordSyncCaptionProps {
  words: WordTimestamp[];
  highlightColor?: string;
}

export const WordSyncCaption: React.FC<WordSyncCaptionProps> = ({
  words = [],
  highlightColor = '#F59E0B',
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentTimeSec = frame / fps;

  const chunkSize = 4;
  const chunks: WordTimestamp[][] = [];
  for (let i = 0; i < words.length; i += chunkSize) {
    chunks.push(words.slice(i, i + chunkSize));
  }

  const activeChunk = chunks.find((chunk) => {
    const start = chunk[0]?.start ?? 0;
    const end = chunk[chunk.length - 1]?.end ?? 0;
    return currentTimeSec >= start - 0.05 && currentTimeSec <= end + 0.15;
  });

  if (!activeChunk) return null;

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'flex-end',
        alignItems: 'center',
        paddingBottom: 290,
        paddingLeft: 56,
        paddingRight: 96,
        pointerEvents: 'none',
        zIndex: 50,
      }}
    >
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          gap: '10px 14px',
          backgroundColor: 'rgba(9, 13, 22, 0.74)',
          backdropFilter: 'blur(8px)',
          padding: '14px 26px',
          borderRadius: 14,
          border: '1px solid rgba(255, 255, 255, 0.1)',
        }}
      >
        {activeChunk.map((item, idx) => {
          const isSpeaking =
            currentTimeSec >= item.start && currentTimeSec <= item.end + 0.08;

          return (
            <span
              key={`${item.word}-${idx}`}
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontSize: 42,
                fontWeight: 800,
                color: isSpeaking ? highlightColor : '#F8FAFC',
                transform: isSpeaking ? 'scale(1.08)' : 'scale(1)',
                transition: 'transform 0.08s ease-out',
                textShadow: '0 4px 16px rgba(0, 0, 0, 0.85)',
              }}
            >
              {item.word}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
