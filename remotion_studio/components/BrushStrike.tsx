import React from "react";
import {interpolate, useCurrentFrame} from "remotion";
import {C, T} from "../theme";

// Coretan kuas bata, terungkap dari kiri ke kanan (wipe). progress 0..1.
export const StrikeLine: React.FC<{progress: number; thickness?: number}> = ({progress, thickness = 10}) => (
  <div
    style={{
      position: "absolute",
      inset: 0,
      overflow: "visible",
      clipPath: `inset(-20px ${(1 - progress) * 100 - progress * 3}% -20px -20px)`,
    }}
  >
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" style={{position: "absolute", inset: 0, width: "100%", height: "100%", overflow: "visible"}}>
      <path d="M-2 54 C 22 40, 55 68, 102 46" fill="none" stroke={C.brick} strokeWidth={thickness} strokeLinecap="round" vectorEffect="non-scaling-stroke" />
    </svg>
  </div>
);

export const BrushStrike: React.FC<{x: number; y: number; width: number; height?: number; delay?: number}> = ({x, y, width, height = 60, delay = 0}) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [delay, delay + T.draw], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <div style={{position: "absolute", left: x - width / 2, top: y - height / 2, width, height}}>
      <StrikeLine progress={progress} />
    </div>
  );
};
