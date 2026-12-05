import React from "react";
import {AbsoluteFill, Sequence} from "remotion";
import {FocusCircle} from "./components/FocusCircle";
import {NewsCard} from "./components/NewsCard";
import {StatCard} from "./components/StatCard";
import {Stamp} from "./components/Stamp";
import type {StudioEl, StudioProps} from "./types";

const El: React.FC<{el: StudioEl; fps: number; format: StudioProps["format"]}> = ({el, fps, format}) => {
  const from = Math.round(el.at * fps);
  const dur = Math.round(el.dur * fps);
  return (
    <Sequence from={from} durationInFrames={dur} layout="none">
      {el.type === "card" && (
        <NewsCard format={format} at={el.anchor} durationInFrames={dur} headline={el.headline} kicker={el.kicker} lines={el.lines} rotate={el.rotate} width={el.width} from={el.from}
          strikeAtFrame={el.strikeAt === undefined ? undefined : Math.round(el.strikeAt * fps)} />
      )}
      {el.type === "stat" && (
        <StatCard format={format} at={el.anchor} durationInFrames={dur} value={el.value} label={el.label} caption={el.caption} width={el.width} rotate={el.rotate} />
      )}
      {el.type === "stamp" && <Stamp format={format} at={el.anchor} text={el.text} durationInFrames={dur} rotate={el.rotate} />}
      {el.type === "focus" && <FocusCircle format={format} at={el.anchor} size={el.size} durationInFrames={dur} rotate={el.rotate} />}
    </Sequence>
  );
};

// LAPISAN OVERLAY SAJA (tanpa footage, tanpa VO, tanpa subtitle), transparan bila preview=false.
// Cocok dengan pola pipeline: Remotion merender overlay, FFmpeg menempelkannya ke video.
export const StudioOverlay: React.FC<StudioProps> = ({scenes, fps, format, preview}) => (
  <AbsoluteFill style={{background: preview ? "linear-gradient(160deg,#3a3b35,#14150f)" : "transparent"}}>
    {scenes.flatMap((s) =>
      s.elements.map((el, i) => <El key={`${s.id}-${i}`} el={{...el, at: el.at + s.start}} fps={fps} format={format} />)
    )}
  </AbsoluteFill>
);
