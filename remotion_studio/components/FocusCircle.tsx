import React from "react";
import {interpolate, useCurrentFrame} from "remotion";
import {anchor, AnchorName, Format} from "../anchors";
import {C, T} from "../theme";

export const FocusCircle: React.FC<{format: Format; at: AnchorName; size?: number; durationInFrames: number; rotate?: number}> = ({format, at, size = 420, durationInFrames, rotate = -8}) => {
  const frame = useCurrentFrame();
  const {x, y} = anchor(format, at);
  const draw = interpolate(frame, [0, T.draw], [0, 1], {extrapolateRight: "clamp"});
  const exit = interpolate(frame, [durationInFrames - T.exit, durationInFrames], [1, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 100 100"
      style={{position: "absolute", left: x - size / 2, top: y - size / 2, opacity: exit, transform: `rotate(${rotate}deg)`, overflow: "visible"}}
    >
      {/* tanpa non-scaling-stroke: ketebalan dalam satuan viewBox (1.7 = sekitar 7px pada size 420) */}
      <ellipse cx="50" cy="50" rx="44" ry="38" pathLength={1} fill="none" stroke={C.brick} strokeWidth={1.7} strokeLinecap="round" strokeDasharray={1} strokeDashoffset={1 - draw} />
    </svg>
  );
};
