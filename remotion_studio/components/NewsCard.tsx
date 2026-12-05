import React from "react";
import {interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {anchor, AnchorName, Format, SIZE} from "../anchors";
import {C, FONT, SPRING, T} from "../theme";
import {StrikeLine} from "./BrushStrike";

export type CardFrom = "top" | "left" | "right" | "bottom";

export type NewsCardProps = {
  format: Format;
  at: AnchorName;
  durationInFrames: number;
  headline: string;
  kicker?: string;
  lines?: string[];
  strikeAtFrame?: number;
  rotate?: number;
  width?: number;
  from?: CardFrom;
};

const OFFSET: Record<CardFrom, [number, number]> = {top: [0, -140], left: [-260, 0], right: [260, 0], bottom: [0, 160]};

export const NewsCard: React.FC<NewsCardProps> = ({format, at, durationInFrames, headline, kicker, lines = [], strikeAtFrame, rotate = -1.5, width, from = "top"}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {x, y} = anchor(format, at);
  const cardW = width ?? (format === "short" ? 880 : 980);
  const narrow = cardW < 800;
  const left = Math.min(Math.max(x - cardW / 2, 60), SIZE[format].w - 60 - cardW);

  const enter = spring({frame, fps, config: SPRING.snappy, durationInFrames: T.enter});
  const exit = interpolate(frame, [durationInFrames - T.exit, durationInFrames], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const [ox, oy] = OFFSET[from];
  const tx = ox * (1 - enter) + exit * ox * 0.4;
  const ty = oy * (1 - enter) + exit * oy * 0.4;
  // gerak halus selama kartu tampil, supaya tidak terasa diam
  const t = durationInFrames > 0 ? frame / durationInFrames : 0;
  const drift = interpolate(t, [0, 1], [0, -14], {extrapolateRight: "clamp"});
  const grow = interpolate(t, [0, 1], [1, 1.025], {extrapolateRight: "clamp"});

  const strike =
    strikeAtFrame === undefined
      ? 0
      : interpolate(frame, [strikeAtFrame, strikeAtFrame + T.draw], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});

  return (
    <div
      style={{
        position: "absolute",
        left,
        top: y,
        width: cardW,
        boxSizing: "border-box",
        padding: "34px 40px 38px",
        background: C.paper,
        color: C.ink,
        boxShadow: "0 18px 40px rgba(0,0,0,.45)",
        transform: `translate(${tx}px, ${ty + drift}px) rotate(${rotate}deg) scale(${grow})`,
        opacity: enter * (1 - exit),
      }}
    >
      {kicker && <div style={{fontFamily: FONT.body, fontSize: 30, letterSpacing: 6, color: C.brick, marginBottom: 10}}>{kicker}</div>}
      <div style={{position: "relative", display: "inline-block"}}>
        <div style={{fontFamily: FONT.headline, fontSize: narrow ? 68 : 84, lineHeight: 1.04, textTransform: "uppercase"}}>{headline}</div>
        {strikeAtFrame !== undefined && <StrikeLine progress={strike} thickness={12} />}
      </div>
      {lines.length > 0 && (
        <div style={{marginTop: 18, borderTop: `3px solid ${C.ink}`, paddingTop: 16}}>
          {lines.map((l) => (
            <div key={l} style={{fontFamily: FONT.body, fontSize: narrow ? 32 : 36, lineHeight: 1.5}}>
              {l}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
