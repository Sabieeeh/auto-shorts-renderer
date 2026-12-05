import React from "react";
import {interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {anchor, AnchorName, Format, SIZE} from "../anchors";
import {C, FONT, SPRING, T} from "../theme";

// Kartu angka besar: untuk data / fakta tunggal (mis. "Rp 18.800", "0 paku").
export const StatCard: React.FC<{
  format: Format;
  at: AnchorName;
  durationInFrames: number;
  value: string;
  label: string;
  caption?: string;
  width?: number;
  rotate?: number;
}> = ({format, at, durationInFrames, value, label, caption, width = 760, rotate = 2}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {x, y} = anchor(format, at);
  const left = Math.min(Math.max(x - width / 2, 60), SIZE[format].w - 60 - width);

  const enter = spring({frame, fps, config: SPRING.snappy, durationInFrames: T.enter});
  const pop = spring({frame: frame - 4, fps, config: SPRING.heavy, durationInFrames: T.stamp});
  const exit = interpolate(frame, [durationInFrames - T.exit, durationInFrames], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const bar = interpolate(frame, [8, 8 + T.draw], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const t = durationInFrames > 0 ? frame / durationInFrames : 0;
  const drift = interpolate(t, [0, 1], [0, -12], {extrapolateRight: "clamp"});

  return (
    <div
      style={{
        position: "absolute",
        left,
        top: y,
        width,
        boxSizing: "border-box",
        padding: "28px 40px 34px",
        background: C.paper,
        color: C.ink,
        textAlign: "center",
        boxShadow: "0 18px 40px rgba(0,0,0,.45)",
        transform: `translateY(${interpolate(enter, [0, 1], [-160, 0]) - exit * 60 + drift}px) rotate(${rotate}deg)`,
        opacity: enter * (1 - exit),
      }}
    >
      <div style={{fontFamily: FONT.headline, fontSize: 230, lineHeight: 1, transform: `scale(${interpolate(pop, [0, 1], [0.6, 1])})`}}>{value}</div>
      <div style={{height: 10, background: C.brick, width: `${bar * 100}%`, margin: "4px auto 14px"}} />
      <div style={{fontFamily: FONT.headline, fontSize: 60, letterSpacing: 3, color: C.brick, textTransform: "uppercase"}}>{label}</div>
      {caption && <div style={{fontFamily: FONT.body, fontSize: 32, lineHeight: 1.4, marginTop: 10}}>{caption}</div>}
    </div>
  );
};
