// REFERENSI POLA: adegan 1 ditulis langsung dari komponen (overlay saja, tanpa footage).
// Agen cukup meniru pola ini, atau lebih baik: isi JSON di scenes/.
import React from "react";
import {AbsoluteFill, Sequence} from "remotion";
import {FocusCircle} from "./components/FocusCircle";
import {NewsCard} from "./components/NewsCard";
import {Stamp} from "./components/Stamp";

export const ExampleScene: React.FC = () => {
  const fps = 30;
  return (
    <AbsoluteFill>
      <Sequence from={Math.round(0.8 * fps)} durationInFrames={Math.round(4.5 * fps)} layout="none">
        <FocusCircle format="short" at="c" size={420} durationInFrames={Math.round(4.5 * fps)} />
      </Sequence>
      <Sequence from={Math.round(0.3 * fps)} durationInFrames={Math.round(4.2 * fps)} layout="none">
        <Stamp format="short" at="tc" text="Bahaya" durationInFrames={Math.round(4.2 * fps)} />
      </Sequence>
      <Sequence from={Math.round(5 * fps)} durationInFrames={Math.round(3.3 * fps)} layout="none">
        <NewsCard format="short" at="tc" durationInFrames={Math.round(3.3 * fps)} kicker="FAKTA" headline="Tanpa satu paku" />
      </Sequence>
    </AbsoluteFill>
  );
};
