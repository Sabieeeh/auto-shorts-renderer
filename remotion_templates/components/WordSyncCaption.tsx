import React from "react";
import { useCurrentFrame, useVideoConfig, spring } from "remotion";
import { WordTiming } from "../types/timeline";

interface WordSyncCaptionProps {
  words: WordTiming[];
  accentColor?: string;
}

export const WordSyncCaption: React.FC<WordSyncCaptionProps> = ({
  words,
  accentColor = "#FFD682",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentTime = frame / fps;

  const CHUNK_SIZE = 4;
  const activeIdx = words.findIndex(
    (w) => currentTime >= w.start - 0.05 && currentTime <= w.end + 0.15
  );

  if (activeIdx === -1) return null;

  const chunkIndex = Math.floor(activeIdx / CHUNK_SIZE);
  const chunk = words.slice(
    chunkIndex * CHUNK_SIZE,
    (chunkIndex + 1) * CHUNK_SIZE
  );

  return (
    <div
      style={{
        position: "absolute",
        bottom: 240,
        left: 48,
        right: 48,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        zIndex: 50,
      }}
    >
      <div
        style={{
          backgroundColor: "rgba(10, 14, 18, 0.78)",
          backdropFilter: "blur(8px)",
          padding: "12px 22px",
          borderRadius: 14,
          border: "1px solid rgba(255,255,255,0.12)",
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "center",
          gap: "8px 12px",
          maxWidth: "92%",
        }}
      >
        {chunk.map((item, idx) => {
          const isCurrent =
            currentTime >= item.start - 0.04 && currentTime <= item.end + 0.08;
          const pop = spring({
            frame: Math.max(0, frame - Math.floor(item.start * fps)),
            fps,
            config: { damping: 14, stiffness: 220 },
          });

          return (
            <span
              key={`${item.start}-${idx}`}
              style={{
                fontFamily: "Inter, Montserrat, sans-serif",
                fontWeight: 800,
                fontSize: 40,
                lineHeight: 1.2,
                letterSpacing: "0.02em",
                color: isCurrent ? accentColor : "#FFFFFF",
                textShadow: "0 2px 10px rgba(0,0,0,0.85)",
                transform: isCurrent ? `scale(${1 + 0.06 * pop})` : "scale(1)",
                display: "inline-block",
                whiteSpace: "pre",
              }}
            >
              {item.word.trim()}{" "}
            </span>
          );
        })}
      </div>
    </div>
  );
};
