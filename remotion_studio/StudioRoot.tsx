import React from "react";
import {Composition} from "remotion";
import {SIZE} from "./anchors";
import {StudioOverlay} from "./StudioOverlay";

export const StudioRoot: React.FC = () => (
  <Composition
    id="StudioOverlay"
    component={StudioOverlay as any}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={{format: "short", fps: 30, scenes: [], preview: false}}
    calculateMetadata={({props}: any) => {
      const fps = props.fps ?? 30;
      const end = Math.max(1, ...props.scenes.map((s: any) => s.end));
      return {
        durationInFrames: props.durationInFrames ?? Math.ceil(end * fps),
        fps,
        width: SIZE[props.format as "short" | "long"].w,
        height: SIZE[props.format as "short" | "long"].h,
      };
    }}
  />
);
