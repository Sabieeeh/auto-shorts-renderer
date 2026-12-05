import React from "react";
import {interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {anchor, AnchorName, Format} from "../anchors";
import {C, FONT, SPRING, T} from "../theme";

export const Stamp: React.FC<{format: Format; at: AnchorName; text: string; durationInFrames: number; rotate?: number}> = ({format, at, text, durationInFrames, rotate = -8}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {x, y} = anchor(format, at);
  const hit = spring({frame, fps, config: SPRING.heavy, durationInFrames: T.stamp});
  const scale = interpolate(hit, [0, 1], [2.4, 1]);
  const exit = interpolate(frame, [durationInFrames - T.exit, durationInFrames], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(-50%,-50%) rotate(${rotate}deg) scale(${scale})`,
        opacity: Math.min(1, frame / 3) * (1 - exit),
        border: `10px solid ${C.brick}`,
        borderRadius: 14,
        padding: "10px 34px",
        color: C.brick,
        fontFamily: FONT.headline,
        fontSize: text.length > 10 ? 92 : 120,
        letterSpacing: 4,
        textTransform: "uppercase",
        whiteSpace: "nowrap",
        background: "rgba(30,31,27,.35)",
      }}
    >
      {text}
    </div>
  );
};
