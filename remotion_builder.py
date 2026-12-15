"""
remotion_builder.py — Generator project Remotion untuk overlay AE-grade (v2.4 Editorial).
- Tanpa pemotongan kata (.slice(0, 3) dihapus) + auto-scale font agar tetap 100% di safe zone
- Tipografi editorial modern kontras tinggi (alas gelap + aksen tajam, tanpa italic bertabrakan)
- Animasi masuk cepat (<= 0.45 detik) sehingga seluruh baris Hook & CTA terbaca tuntas
"""

import os
import shutil
from typing import Dict, Optional


_PACKAGE_JSON = r"""{"name":"overlay","version":"1.0.0","private":true,"dependencies":{"remotion":"4.0.352","@remotion/cli":"4.0.352","react":"18.3.1","react-dom":"18.3.1","@remotion/google-fonts":"4.0.352","@remotion/motion-blur":"4.0.352","@remotion/paths":"4.0.352","@remotion/transitions":"4.0.352"}}"""

_TSCONFIG_JSON = r"""{"compilerOptions":{"target":"ES2020","module":"ESNext","moduleResolution":"Bundler","jsx":"react-jsx","strict":false,"skipLibCheck":true,"esModuleInterop":true,"noEmit":true},"include":["src"]}"""

_INDEX_TS = r"""import {registerRoot} from "remotion";
import {Root} from "./Root";
registerRoot(Root);
"""

_TALKING_HEAD_ROTO_TSX = r"""import React from "react";
import {AbsoluteFill, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

type Mode = "hero" | "corner";

export const TalkingHeadRoto: React.FC<{
  rotoVideoFile: string;
  mode: Mode;
  fromMode?: Mode;
  startFrom?: number;
}> = ({rotoVideoFile, mode, fromMode = mode, startFrom = 0}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const progress = spring({
    frame,
    fps,
    config: {damping: 16, stiffness: 110, mass: 0.8},
  });
  const fromScale = fromMode === "hero" ? 0.92 : 0.58;
  const toScale = mode === "hero" ? 0.92 : 0.58;
  const fromX = fromMode === "hero" ? 0 : 230;
  const toX = mode === "hero" ? 0 : 230;
  const scale = fromScale + (toScale - fromScale) * progress;
  const translateX = fromX + (toX - fromX) * progress;

  return (
    <AbsoluteFill style={{pointerEvents: "none", overflow: "hidden"}}>
      <OffthreadVideo
        src={staticFile(rotoVideoFile)}
        startFrom={startFrom + frame}
        muted
        transparent
        style={{
          position: "absolute", inset: 0, width: "100%", height: "100%",
          objectFit: "contain", objectPosition: "center bottom",
          transform: `translateX(${translateX}px) scale(${scale})`,
          transformOrigin: "center bottom",
          filter: "drop-shadow(0px 14px 28px rgba(0, 0, 0, 0.55))",
        }}
      />
    </AbsoluteFill>
  );
};
"""

_ANIMATED_BACKDROP_TSX = r"""import React from "react";
import {AbsoluteFill, OffthreadVideo, interpolate, staticFile, useCurrentFrame} from "remotion";

export const AnimatedBackdrop: React.FC<{
  src: string;
  durationInFrames: number;
  blurredRanges: [number, number][];
}> = ({src, durationInFrames, blurredRanges}) => {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [1, 1.06], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const blurred = blurredRanges.some(([from, to]) => frame >= from && frame < to);

  return (
    <AbsoluteFill style={{overflow: "hidden", pointerEvents: "none"}}>
      <OffthreadVideo
        src={staticFile(src)}
        startFrom={frame}
        muted
        style={{
          width: "100%", height: "100%", objectFit: "cover",
          transform: `scale(${scale})`,
          filter: blurred ? "blur(14px) brightness(0.62)" : undefined,
        }}
      />
    </AbsoluteFill>
  );
};
"""


def _build_root_tsx(out_w: int, out_h: int) -> str:
    return f"""import React from "react";
import {{Composition}} from "remotion";
import {{Overlay}} from "./Overlay";
import {{ClipperOverlay}} from "./ClipperOverlay";
import {{MainComposition as ModularMain}} from "./modular/MainComposition";
export const Root: React.FC = () => {{
  return (
    <>
      <Composition
        id="ModularDirector"
        component={{ModularMain as any}}
        width={{{out_w}}}
        height={{{out_h}}}
        fps={{30}}
        durationInFrames={{300}}
        defaultProps={{{{
          timeline: {{ total_duration_sec: 10, words: [], scenes: [] }},
          durationInFrames: 300,
        }}}}
        calculateMetadata={{({{props}}: any) => ({{
          durationInFrames: Math.max(30, props.durationInFrames || 300),
        }})}}
      />
      <Composition
        id="Overlay"
        component={{Overlay as any}}
        width={{{out_w}}}
        height={{{out_h}}}
        fps={{30}}
        durationInFrames={{300}}
        defaultProps={{{{
          overlays: [],
          fps: 30,
          images: [],
          newsCards: [],
          captions: [],
          theme: null,
          glassSrc: null,
          durationInFrames: 300,
          applyGlobalRig: true,
          hasTalkingHead: false,
          rotoVideoFile: "",
          backdropVideoFile: "",
        }}}}
        calculateMetadata={{({{props}}: any) => ({{
          durationInFrames: props.durationInFrames,
          fps: props.fps,
        }})}}
      />
      <Composition
        id="ClipperOverlay"
        component={{ClipperOverlay as any}}
        width={{1080}}
        height={{1920}}
        fps={{30}}
        durationInFrames={{300}}
        defaultProps={{{{
          judul: [], konteks: "", sumber: "", words: [], durationInFrames: 300,
        }}}}
        calculateMetadata={{({{props}}: any) => ({{
          durationInFrames: props.durationInFrames,
          fps: 30,
        }})}}
      />
    </>
  );
}};
"""


_CLIPPER_OVERLAY_TSX = r"""import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from "remotion";
import {loadFont} from "@remotion/google-fonts/Montserrat";

const font: any = loadFont("normal", {weights: ["600", "700", "800"], subsets: ["latin"]});

export const ClipperOverlay: React.FC<any> = ({judul = [], konteks = "", sumber = "", words = []}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const time = frame / fps;
  const active = words.find((word: any) => time >= word.t0 && time < word.t1);
  const lines = (Array.isArray(judul) ? judul : [String(judul)]).slice(0, 2);

  return (
    <AbsoluteFill style={{fontFamily: `${font.fontFamily}, 'DejaVu Sans', sans-serif`, pointerEvents: "none"}}>
      <div style={{
        position: "absolute", inset: "0 0 auto", height: 410,
        background: "linear-gradient(112deg, #0F2347 0%, #1A3668 100%)",
        borderRadius: "0 0 50% 7% / 0 0 8% 6%",
        boxShadow: "0 12px 26px rgba(0,0,0,0.28)",
      }} />
      <div style={{
        position: "absolute", top: 165, left: 80, width: 920, height: 215,
        display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center",
        gap: 5, textAlign: "center", color: "#FFFFFF", fontWeight: 800,
        fontSize: Math.min(82, ...lines.map((line: string) => 900 / Math.max(line.length * 0.62, 1))),
        lineHeight: 1.04, textShadow: "0 3px 12px rgba(0,0,0,0.38)",
      }}>
        {lines.map((line: string, index: number) => (
          <div key={index} style={{color: index === lines.length - 1 ? "#FFE45C" : "#FFFFFF"}}>{line}</div>
        ))}
      </div>
      <div style={{
        position: "absolute", top: 1420, left: 52, width: 976, height: 100,
        boxSizing: "border-box", padding: "11px 20px 9px", borderRadius: 10,
        backgroundColor: "rgba(15,35,71,0.96)", borderLeft: "8px solid #F2C94C",
        color: "#FFFFFF", display: "flex", flexDirection: "column", justifyContent: "center",
        overflow: "hidden",
      }}>
        <div style={{display: "flex", alignItems: "center", gap: 12, minHeight: 29}}>
          <span style={{fontSize: 17, fontWeight: 800, color: "#0F2347", backgroundColor: "#F2C94C", padding: "4px 9px", borderRadius: 3}}>KONTEKS</span>
          <span style={{fontSize: 22, fontWeight: 700, lineHeight: 1.14, maxHeight: 50}}>{konteks}</span>
        </div>
        <div style={{marginTop: 4, paddingLeft: 102, color: "#C8D4EA", fontSize: 15, fontWeight: 600, lineHeight: 1.1}}>{sumber}</div>
      </div>
      <div style={{
        position: "absolute", top: 1530, left: 100, width: 880, height: 110,
        display: "flex", justifyContent: "center", alignItems: "center",
      }}>
        {active ? <div style={{
          padding: "13px 28px", borderRadius: 8, backgroundColor: "rgba(0,0,0,0.72)",
          color: "#FFFFFF", fontSize: 48, lineHeight: 1.05, fontWeight: 800,
          textAlign: "center", textShadow: "0 2px 6px rgba(0,0,0,0.8)",
        }}>{String(active.w || "").toUpperCase()}</div> : null}
      </div>
    </AbsoluteFill>
  );
};
"""


_OVERLAY_TSX = r"""import React, {createContext, useContext, useMemo} from "react";
import {
  AbsoluteFill, Sequence, OffthreadVideo, useCurrentFrame, useVideoConfig, spring, interpolate,
  Easing, staticFile, Img,
} from "remotion";
import {CameraMotionBlur} from "@remotion/motion-blur";
import {evolvePath} from "@remotion/paths";
import {loadFont as loadMontserrat} from "@remotion/google-fonts/Montserrat";
import {loadFont as loadOswald} from "@remotion/google-fonts/Oswald";
import {AnimatedBackdrop} from "./AnimatedBackdrop";
import {TalkingHeadRoto} from "./TalkingHeadRoto";

const mont: any = loadMontserrat("normal", {weights: ["600", "700", "800"], subsets: ["latin"]});
const osw: any = loadOswald("normal", {weights: ["700"], subsets: ["latin"]});

const F_DISPLAY = `${mont.fontFamily}, 'DejaVu Sans', Verdana, sans-serif`;
const F_COND = `${osw.fontFamily}, 'DejaVu Sans Condensed', 'DejaVu Sans', sans-serif`;

const DEFAULT_C = {
  green: "#1F3D2B", dark: "#162E20", cream: "#F2E8D5",
  orange: "#E08A2E", black: "#111111", mid: "#2D5C43",
};
const ThemeCtx = createContext<any>(DEFAULT_C);
const useC = () => useContext(ThemeCtx);
const CfgCtx = createContext<any>({glass: null});

const clamp: any = {extrapolateLeft: "clamp", extrapolateRight: "clamp"};
const SPR_SNAP = {damping: 18, stiffness: 320, mass: 0.5};
const SPR_FLOAT = {damping: 16, stiffness: 210, mass: 0.65};
const ENTER_FRAMES = 6;
const up = (s: any) => String(s || "").toUpperCase();
const VOX_PAPER = "#F6F1E3";
const VOX_INK = "#181818";
const VOX_YELLOW = "#FFE600";
const VOX_RED = "#E63946";

const VoxPaperCanvas: React.FC = () => (
  <AbsoluteFill style={{pointerEvents: "none", overflow: "hidden"}}>
    <AbsoluteFill style={{backgroundColor: VOX_PAPER, opacity: 0.18}} />
    <AbsoluteFill style={{
      opacity: 0.18,
      backgroundImage: "linear-gradient(rgba(24,24,24,0.12) 1px, transparent 1px), linear-gradient(90deg, rgba(24,24,24,0.12) 1px, transparent 1px)",
      backgroundSize: "54px 54px",
    }} />
    <AbsoluteFill style={{
      opacity: 0.05,
      backgroundImage: "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.7'/%3E%3C/svg%3E\")",
      mixBlendMode: "multiply",
    }} />
  </AbsoluteFill>
);

const VoxHighlighter: React.FC<any> = ({text, delay = 0, serif = false}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const progress = interpolate(f, [delay, delay + ENTER_FRAMES], [0, 1], clamp);
  const safeTop = height > 1500 ? 220 : 90;
  const safeBottom = height > 1500 ? 440 : 110;
  const fontSize = Math.min(height > 1500 ? 76 : 48, width * 0.085);
  const lines = wrapLines(String(text || "").split("\n"), width > height ? 34 : 18);

  return (
    <div style={{
      position: "relative", display: "flex", flexDirection: "column", gap: 12,
      maxWidth: width - 128, maxHeight: height - safeTop - safeBottom,
      color: VOX_INK,
      fontFamily: serif ? "'Merriweather', Georgia, 'Times New Roman', serif" : "Inter, Arial, sans-serif",
      fontWeight: 800, fontSize, lineHeight: 1.16, textAlign: "center",
    }}>
      {lines.map((line, i) => (
        <div key={i} style={{position: "relative", padding: "0 6px", overflow: "hidden"}}>
          <div style={{
            position: "absolute", left: 0, top: "12%", bottom: "8%",
            width: `${progress * 100}%`, backgroundColor: VOX_YELLOW,
          }} />
          <span style={{position: "relative"}}>{line.replace(/^\*/, "")}</span>
        </div>
      ))}
    </div>
  );
};

const VoxDataCard: React.FC<any> = ({o, dur}) => {
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const progress = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_FLOAT, durationInFrames: ENTER_FRAMES})));
  const exitFade = interpolate(f, [Math.max(1, dur - ENTER_FRAMES), dur], [1, 0], clamp);
  const isQuote = o.type === "marker_quote";
  const raw = isQuote
    ? (o.text || (Array.isArray(o.lines) ? o.lines.join(" ") : "") || o.label || "")
    : (o.lines || [o.value || o.label || o.text || o.badge || "FAKTA"]);
  const text = Array.isArray(raw) ? raw.join("\n") : String(raw);
  const isChart = o.type === "stat_counter";
  const isMap = o.type === "camera_beat";
  const value = Number(o.value ?? 0);
  const safeTop = height > 1500 ? 220 : 90;
  const safeBottom = height > 1500 ? 440 : 110;

  return (
    <AbsoluteFill style={{
      alignItems: "center", justifyContent: "center",
      padding: `${safeTop}px 64px ${safeBottom}px`, boxSizing: "border-box",
      opacity: exitFade,
    }}>
      <div style={{
        position: "relative", width: "100%", maxWidth: 900,
        padding: isChart ? "44px 38px" : "32px 34px",
        boxSizing: "border-box", backgroundColor: VOX_PAPER,
        color: VOX_INK, border: `3px solid ${VOX_INK}`,
        boxShadow: `12px 12px 0 ${isChart ? VOX_RED : "rgba(24,24,24,0.2)"}`,
        transform: `translateY(${(1 - progress) * 28}px) scale(${0.94 + progress * 0.06})`,
        opacity: progress,
        fontFamily: isQuote ? "'Merriweather', Georgia, 'Times New Roman', serif" : "Inter, Arial, sans-serif",
      }}>
        <div style={{
          position: "absolute", top: 0, right: 0, width: 28, height: 28,
          backgroundColor: isChart ? VOX_RED : VOX_YELLOW,
        }} />
        {(o.badge || o.kicker || isMap) ? (
          <div style={{
            display: "inline-block", marginBottom: 16, padding: "7px 12px",
            color: VOX_INK, backgroundColor: isMap ? VOX_RED : VOX_YELLOW,
            fontSize: 20, fontWeight: 800, letterSpacing: 2,
          }}>{up(o.badge || o.kicker || "PETA")}</div>
        ) : null}
        {isChart ? (
          <div style={{fontFamily: "Inter, Arial, sans-serif", fontSize: Math.min(112, width * 0.12), fontWeight: 900, lineHeight: 1}}>
            {o.prefix || ""}{Math.round(value * progress).toLocaleString("id-ID")}{o.suffix || ""}
          </div>
        ) : (
          <VoxHighlighter text={text} serif={isQuote} />
        )}
        {o.label ? (
          <div style={{
            marginTop: 18, fontSize: 25, lineHeight: 1.25, fontWeight: 700,
            color: VOX_INK, borderTop: `2px solid ${VOX_INK}`, paddingTop: 14,
          }}>{up(o.label)}</div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

const VoxNewsCard: React.FC<any> = ({card, index}) => {
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const entry = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_FLOAT, durationInFrames: ENTER_FRAMES})));
  const rotation = Math.sin(f * 0.02 + index) * 1.5;
  const safeTop = height > 1500 ? 220 : 90;
  const safeBottom = height > 1500 ? 440 : 110;
  const cardW = Math.min(width - 128, 820);
  const cardH = Math.min(height - safeTop - safeBottom - 80, 930);
  return (
    <AbsoluteFill style={{
      alignItems: "center", justifyContent: "center",
      padding: `${safeTop}px 64px ${safeBottom}px`, boxSizing: "border-box",
      pointerEvents: "none",
    }}>
      <div style={{
        position: "relative", width: cardW, maxHeight: cardH, padding: 18,
        boxSizing: "border-box", backgroundColor: "#FFFFFF",
        border: "1px solid rgba(24,24,24,0.22)",
        boxShadow: "0 22px 56px rgba(24,24,24,0.32)",
        transform: `rotate(${rotation}deg) scale(${0.92 + entry * 0.08 + f * 0.00015})`,
        opacity: Math.min(1, entry * 2),
      }}>
        <div style={{
          position: "absolute", top: 24, right: 24, zIndex: 1,
          padding: "8px 12px", color: "#FFFFFF", backgroundColor: VOX_RED,
          fontFamily: "Inter, Arial, sans-serif", fontSize: 16, fontWeight: 800,
          letterSpacing: 1.5,
        }}>{card.source || "BERITA"}</div>
        <Img src={staticFile(card.src)} style={{
          display: "block", width: "100%", maxHeight: cardH - 36,
          objectFit: "contain", backgroundColor: VOX_PAPER,
        }} />
      </div>
    </AbsoluteFill>
  );
};

// Safe zone: di atas subtitle (y=1470) dan di bawah top bar (y=270)
const ZONE = (isLand: boolean) => ({
  top: isLand ? 90 : 270,
  bottom: isLand ? 810 : 1150,
  sub: isLand ? 996 : 1470,
});
const zoneMid = (isLand: boolean) => (ZONE(isLand).top + ZONE(isLand).bottom) / 2;

const SUB_SHADOW = "0 2px 4px rgba(0,0,0,0.85), 0 4px 14px rgba(0,0,0,0.65)";

const fitSize = (txt: string, max: number, width: number) =>
  Math.max(28, Math.min(max, width / (Math.max(txt.length, 1) * 0.64)));

const keyWord = (text: string): string => {
  const ws = String(text || "").split(/\s+/).filter(Boolean);
  let best = "";
  for (const w of ws) {
    if (w.replace(/[^A-Za-z0-9\u00c0-\u00ff]/g, "").length >= best.replace(/[^A-Za-z0-9\u00c0-\u00ff]/g, "").length) {
      best = w;
    }
  }
  return best;
};

// Bungkus baris secara utuh TANPA memotong kata terakhir
const wrapLines = (rawLines: string[], maxChars = 19): string[] => {
  const out: string[] = [];
  for (const raw0 of rawLines) {
    const s0 = String(raw0 || "");
    const star = s0.trim().startsWith("*");
    const words = s0.replace(/^\s*\*/, "").trim().split(/\s+/).filter(Boolean);
    let cur = "";
    const flush = () => { if (cur) out.push((star ? "*" : "") + cur); cur = ""; };
    for (const w of words) {
      if (!cur) cur = w;
      else if ((cur + " " + w).length <= maxChars) cur += " " + w;
      else { flush(); cur = w; }
    }
    flush();
  }
  return out;
};

const MotionStage: React.FC<any> = ({dur, children, driftDir = -1}) => {
  const f = useCurrentFrame();
  const outStart = Math.max(1, dur - ENTER_FRAMES);
  const outP = interpolate(f, [outStart, dur], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
  const opacity = 1 - outP;
  const scale = 1 - outP * 0.04;
  const ty = outP * 16 * driftDir;
  return (
    <AbsoluteFill style={{
      opacity,
      transform: `translateY(${ty}px) scale(${scale})`,
      fontFamily: F_DISPLAY,
    }}>
      {children}
    </AbsoluteFill>
  );
};

const WipeReveal: React.FC<any> = ({delay = 0, children, style = {}}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = Math.min(1, Math.max(0, spring({frame: f - delay, fps, config: SPR_SNAP, durationInFrames: ENTER_FRAMES})));
  return (
    <div style={{overflow: "hidden", padding: "0.08em 0", margin: "-0.08em 0", ...style}}>
      <div style={{
        transform: `translateY(${(1 - p) * 90}%)`,
        opacity: Math.min(1, p * 2.2),
      }}>
        {children}
      </div>
    </div>
  );
};

const BrushMark: React.FC<any> = ({delay = 0, color, children}) => {
  const f = useCurrentFrame();
  const w = interpolate(f, [delay, delay + 8], [0, 1], {...clamp, easing: Easing.out(Easing.exp)});
  return (
    <span style={{position: "relative", display: "inline-block", padding: "2px 14px", margin: "0 2px"}}>
      <span style={{
        position: "absolute", inset: 0,
        background: color, borderRadius: 8,
        transformOrigin: "0 50%", transform: `scaleX(${w})`,
        boxShadow: "0 4px 16px rgba(0,0,0,0.4)",
      }} />
      <span style={{position: "relative"}}>{children}</span>
    </span>
  );
};

const HighlightedSentence: React.FC<any> = ({text, delay = 4, color, ink}) => {
  const key = keyWord(text);
  const idx = key ? text.lastIndexOf(key) : -1;
  const posRatio = idx >= 0 ? idx / Math.max(text.length, 1) : 1;
  const tooLong = key.length > 11;
  const nearEdge = posRatio > 0.72 || posRatio < 0.05;
  if (idx < 0 || text.trim().split(/\s+/).length < 2 || tooLong || nearEdge) {
    return <>{text}</>;
  }
  return (
    <>
      {text.slice(0, idx)}
      <BrushMark delay={delay} color={color}>
        <span style={{color: ink}}>{key}</span>
      </BrushMark>
      {text.slice(idx + key.length)}
    </>
  );
};

const CameraRig: React.FC<{children: React.ReactNode}> = ({children}) => {
  const f = useCurrentFrame();
  const panX = Math.sin(f * 0.03) * 4;
  const panY = Math.cos(f * 0.025) * 4;
  const zoom = 1.006 + Math.sin(f * 0.025) * 0.005;
  return (
    <div style={{
      position: "absolute",
      inset: 0,
      transform: `translate3d(${panX}px, ${panY}px, 0) scale(${zoom})`,
      transformOrigin: "center center",
    }}>
      {children}
    </div>
  );
};

const PathCallout: React.FC<{d?: string; color?: string; startFrame?: number}> = ({
  d = "M 40 220 Q 180 60 360 140 T 620 90",
  color = "#FF4D2D",
  startFrame = 0,
}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const prog = Math.min(1, Math.max(0, spring({frame: f - startFrame, fps, config: SPR_SNAP, durationInFrames: ENTER_FRAMES})));
  const evo = evolvePath(prog, d);
  return (
    <svg width="700" height="300" viewBox="0 0 700 300" style={{overflow: "visible"}}>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth={10}
        strokeLinecap="round"
        strokeDasharray={evo.strokeDasharray}
        strokeDashoffset={evo.strokeDashoffset}
      />
    </svg>
  );
};

// ── ROTO_TYPO (subjek di depan teks) ─────────────────────────────────────
const RotoTypo: React.FC<any> = ({o, dur}) => {
  const C = useC();
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isLand = width > height;
  const rawLines = Array.isArray(o.lines) && o.lines.length ? o.lines : [o.text || "SOROTAN"];
  const lines = wrapLines(rawLines, isLand ? 18 : 13);
  const bgDim = interpolate(f, [0, 6], [0, 1], clamp);
  const boxH = isLand ? 540 : 720;
  const boxTop = Math.round(zoneMid(isLand) - boxH / 2);
  const longestLen = Math.max(...lines.map((l) => l.replace(/^\*/, "").length), 4);
  const fontSize = Math.max(
    54,
    Math.min(
      isLand ? 148 : 156,
      (isLand ? 1500 : 880) / (longestLen * 0.56),
      (boxH - 60) / (Math.max(lines.length, 1) * 1.08)
    )
  );

  return (
    <MotionStage dur={dur}>
      <div style={{
        position: "absolute", inset: 0, opacity: bgDim * 0.5,
        background: "radial-gradient(circle at center, rgba(0,0,0,0.55) 0%, rgba(0,0,0,0.15) 75%)",
      }} />
      <div style={{
        position: "absolute", left: 48, right: 48, top: boxTop, height: boxH,
        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
      }}>
        {lines.map((raw, i) => {
          const l = raw.replace(/^\*/, "");
          const isAccent = raw.startsWith("*") || i === lines.length - 1;
          const p = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_SNAP, durationInFrames: ENTER_FRAMES})));
          return (
            <div key={i} style={{
              fontFamily: F_COND, fontWeight: 700,
              fontSize, lineHeight: 0.98, letterSpacing: 2,
              color: isAccent ? C.orange : C.cream,
              textShadow: "0 10px 32px rgba(0,0,0,0.95), 0 2px 6px rgba(0,0,0,0.9)",
              transform: `translateY(${(1 - p) * 50}px) scale(${0.94 + p * 0.06})`,
              opacity: p,
              textAlign: "center",
            }}>
              {l}
            </div>
          );
        })}
      </div>
      {o.rotoSrc ? (
        <OffthreadVideo
          src={staticFile(o.rotoSrc)}
          style={{position: "absolute", inset: 0, width, height, objectFit: "cover"}}
        />
      ) : null}
    </MotionStage>
  );
};

// ── KINETIC_TYPO (Editorial Modern — kontras tinggi, utuh di safe zone) ──
const KineticTypo: React.FC<any> = ({o, dur}) => {
  const C = useC();
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isLand = width > height;
  const rawLines = Array.isArray(o.lines) && o.lines.length
    ? o.lines
    : [o.text || o.value || "SOROTAN UTAMA"];
  const lines = wrapLines(rawLines, isLand ? 28 : 19);
  const kicker = up(o.kicker || o.badge || "");
  const starIdx = lines.findIndex((l) => l.startsWith("*"));
  const accentIdx = starIdx >= 0 ? starIdx : (lines.length > 1 ? lines.length - 1 : -1);
  const isCTA = !!o._is_cta;

  const entry = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_SNAP, durationInFrames: ENTER_FRAMES})));
  const lineGrow = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_SNAP, durationInFrames: ENTER_FRAMES})));

  // Safe zone vertikal: CTA agak naik agar tidak bertabrakan dengan subtitle
  const boxH = isLand ? 480 : (isCTA ? 460 : 620);
  const boxTop = Math.round(
    (isCTA ? (zoneMid(isLand) - 120) : zoneMid(isLand)) - boxH / 2
  );
  const maxW = isLand ? 1440 : (isCTA ? 780 : 840);
  const longestLen = Math.max(...lines.map((l) => l.replace(/^\*/, "").length), 4);
  const maxFont = isLand ? 84 : (isCTA ? 68 : 82);
  const size = Math.max(
    36,
    Math.min(
      maxFont,
      maxW / (longestLen * 0.62),
      (boxH - 150) / (Math.max(lines.length, 1) * 1.35)
    )
  );

  return (
    <MotionStage dur={dur}>
      <div style={{
        position: "absolute", left: 64, right: 64, top: boxTop, height: boxH,
        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
      }}>
        {/* Kartu editorial gelap kontras tinggi agar teks selalu terbaca di atas video apa pun */}
        <div style={{
          padding: isLand ? "36px 56px" : "34px 36px",
          borderRadius: 24,
          background: "linear-gradient(160deg, rgba(12,16,14,0.86) 0%, rgba(18,22,20,0.92) 100%)",
          border: "1.5px solid rgba(255,255,255,0.16)",
          boxShadow: "0 24px 60px rgba(0,0,0,0.68)",
          display: "flex", flexDirection: "column", alignItems: "center",
          maxWidth: isLand ? 1540 : 920,
          transform: `translateY(${(1 - entry) * 28}px) scale(${0.95 + entry * 0.05})`,
          opacity: Math.min(1, entry * 2),
        }}>
          {kicker ? (
            <WipeReveal delay={0} style={{marginBottom: 16}}>
              <div style={{
                fontFamily: F_COND, fontWeight: 700, fontSize: isLand ? 24 : 25,
                letterSpacing: 4, color: C.black, background: C.orange,
                padding: "5px 18px", borderRadius: 999,
              }}>
                {kicker}
              </div>
            </WipeReveal>
          ) : null}

          <div style={{display: "flex", flexDirection: "column", alignItems: "center", gap: 10}}>
            {lines.map((raw, i) => {
              const l = raw.replace(/^\*/, "");
              const accent = i === accentIdx;
              return (
                <WipeReveal key={i} delay={2 + i * 3} style={{textAlign: "center"}}>
                  {accent ? (
                    <div style={{
                      fontFamily: F_DISPLAY, fontWeight: 800,
                      fontSize: size * 0.92, lineHeight: 1.15,
                      color: C.black, letterSpacing: 1,
                      background: C.orange,
                      padding: "8px 24px", borderRadius: 12,
                      boxShadow: "0 8px 24px rgba(0,0,0,0.35)",
                    }}>
                      {l}
                    </div>
                  ) : (
                    <div style={{
                      fontFamily: F_DISPLAY, fontWeight: 800,
                      fontSize: size, lineHeight: 1.16,
                      color: C.cream, letterSpacing: 1,
                      textShadow: "0 3px 12px rgba(0,0,0,0.5)",
                    }}>
                      {lines.length === 1 ? (
                        <HighlightedSentence text={l} delay={4} color={C.orange} ink={C.black} />
                      ) : l}
                    </div>
                  )}
                </WipeReveal>
              );
            })}
          </div>

          <div style={{
            marginTop: 20, height: 4, borderRadius: 2,
            width: isLand ? 420 : 280,
            transform: `scaleX(${lineGrow})`,
            transformOrigin: "center center",
            background: `linear-gradient(90deg, transparent 0%, ${C.orange} 50%, transparent 100%)`,
          }} />
        </div>
      </div>
    </MotionStage>
  );
};

const MarkerQuote: React.FC<any> = ({o, dur}) => {
  const C = useC();
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isLand = width > height;

  const rawText = up(o.text || (Array.isArray(o.lines) ? o.lines.join(" ") : "") || o.label || "");
  const badge = up(o.badge || o.kicker || "FAKTA LAPANGAN");
  const lines = wrapLines([rawText], isLand ? 36 : 22).map((l) => l.replace(/^\*/, ""));
  const longest = lines.reduce((a, b) => (a.length >= b.length ? a : b), "");
  const fs = fitSize(longest, isLand ? 48 : 48, isLand ? 1280 : 780);
  const lh = Math.round(fs * 1.26);

  const barGrow = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_SNAP, durationInFrames: ENTER_FRAMES})));
  const blockH = 56 + lines.length * lh + 24;
  const topY = Math.round(zoneMid(isLand) - blockH / 2);
  const leftX = isLand ? 220 : 76;

  return (
    <MotionStage dur={dur}>
      <div style={{
        position: "absolute", left: leftX - 24, right: isLand ? 220 : 76, top: topY - 24, height: blockH + 48,
        background: "linear-gradient(135deg, rgba(12,16,14,0.88) 0%, rgba(18,22,20,0.78) 100%)",
        border: "1.5px solid rgba(255,255,255,0.14)",
        borderRadius: 20,
        boxShadow: "0 20px 50px rgba(0,0,0,0.6)",
      }} />

      <div style={{position: "absolute", left: leftX, right: isLand ? 240 : 92, top: topY}}>
        <div style={{
          position: "absolute", left: 0, top: 0, width: 7, borderRadius: 4,
          height: blockH * barGrow,
          background: C.orange,
        }} />

        <div style={{paddingLeft: 28}}>
          <WipeReveal>
            <div style={{
              fontFamily: F_COND, fontWeight: 700, fontSize: 22, letterSpacing: 4,
              color: C.orange, marginBottom: 10,
            }}>
              {badge}
            </div>
          </WipeReveal>

          {lines.map((ln, i) => (
            <WipeReveal key={i}>
              <div style={{
                fontWeight: 800, fontSize: fs, lineHeight: `${lh}px`, color: C.cream,
              }}>
                <HighlightedSentence text={ln} color={C.orange} ink={C.black} />
              </div>
            </WipeReveal>
          ))}
        </div>
      </div>
    </MotionStage>
  );
};

const StatCounter: React.FC<any> = ({o, dur}) => {
  const C = useC();
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isLand = width > height;
  const p = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_FLOAT, durationInFrames: ENTER_FRAMES})));

  const rawNum = Number(o.value ?? String(o.number || "0").replace(/[^0-9.-]/g, "")) || 0;
  const curVal = Math.round(rawNum * p);
  const formatted = curVal.toLocaleString("id-ID");
  const prefix = o.prefix || "";
  const suffix = o.suffix || "";
  const label = (o.label || o.text || "").toUpperCase();

  const boxH = isLand ? 420 : 520;
  const boxTop = Math.round(zoneMid(isLand) - boxH / 2);

  return (
    <MotionStage dur={dur}>
      <div style={{
        position: "absolute", left: 64, right: 64, top: boxTop, height: boxH,
        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
        transform: `translateY(${(1 - p) * 32}px) scale(${0.94 + p * 0.06})`,
        opacity: p,
      }}>
        <div style={{
          padding: isLand ? "36px 56px" : "34px 40px",
          borderRadius: 24,
          background: "linear-gradient(160deg, rgba(12,16,14,0.88) 0%, rgba(18,22,20,0.92) 100%)",
          border: "1.5px solid rgba(255,255,255,0.16)",
          boxShadow: "0 24px 60px rgba(0,0,0,0.68)",
          display: "flex", flexDirection: "column", alignItems: "center",
        }}>
          {o.kicker ? (
            <div style={{
              fontFamily: F_COND, fontWeight: 700, fontSize: isLand ? 24 : 25,
              letterSpacing: 4, color: C.black, backgroundColor: C.orange,
              padding: "5px 18px", borderRadius: 999, marginBottom: 14,
            }}>
              {o.kicker}
            </div>
          ) : null}
          <div style={{
            fontFamily: F_COND, fontWeight: 700,
            fontSize: isLand ? 124 : 132, lineHeight: 1, letterSpacing: 2,
            color: C.orange,
            textAlign: "center",
          }}>
            {prefix}{formatted}{suffix}
          </div>
          {label ? (
            <div style={{
              fontFamily: F_DISPLAY, fontWeight: 800,
              fontSize: isLand ? 32 : 36, lineHeight: 1.25,
              color: C.cream, marginTop: 14, textAlign: "center",
              letterSpacing: 1,
            }}>
              {label}
            </div>
          ) : null}
        </div>
      </div>
    </MotionStage>
  );
};

const DrawOn: React.FC<any> = ({o, dur}) => {
  const C = useC();
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isLand = width > height;
  const p = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_FLOAT, durationInFrames: ENTER_FRAMES})));

  const shape = o.shape || "circle";
  const label = (o.label || o.text || "").toUpperCase();
  const paths: Record<string, string> = {
    circle: "M 350 40 C 560 35, 650 110, 640 190 C 630 270, 480 310, 330 305 C 160 300, 60 245, 70 165 C 80 85, 220 35, 385 45",
    underline: "M 70 210 Q 350 185 630 205 M 110 235 Q 360 215 590 232",
    arrow: "M 110 250 Q 260 110 540 125 M 485 85 L 550 126 L 490 172",
  };
  const d = paths[shape] || paths.circle;
  const evo = evolvePath(p, d);

  const boxH = isLand ? 420 : 520;
  const boxTop = Math.round(zoneMid(isLand) - boxH / 2);

  return (
    <MotionStage dur={dur}>
      <div style={{
        position: "absolute", left: 40, right: 40, top: boxTop, height: boxH,
        display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
      }}>
        <svg width="700" height="340" viewBox="0 0 700 340" style={{overflow: "visible"}}>
          <path
            d={d}
            fill="none"
            stroke={C.orange}
            strokeWidth={12}
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeDasharray={evo.strokeDasharray}
            strokeDashoffset={evo.strokeDashoffset}
            style={{filter: "drop-shadow(0 8px 18px rgba(0,0,0,0.85))"}}
          />
        </svg>
        {label ? (
          <div style={{
            position: "absolute",
            fontFamily: F_COND, fontWeight: 700,
            fontSize: isLand ? 76 : 80, lineHeight: 1.05, letterSpacing: 1.5,
            color: C.cream,
            background: "rgba(12,16,14,0.82)",
            padding: "8px 24px",
            borderRadius: 14,
            textAlign: "center",
            opacity: p,
            transform: `scale(${0.92 + p * 0.08})`,
          }}>
            {label}
          </div>
        ) : null}
      </div>
    </MotionStage>
  );
};

const FloatingCard: React.FC<any> = ({o, dur}) => {
  const C = useC();
  const {glass} = useContext(CfgCtx);
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isLand = width > height;

  const entry = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_FLOAT, durationInFrames: ENTER_FRAMES})));
  const bobY = Math.sin(f * 0.09) * 6;
  const sweepX = interpolate(f, [6, 28], [-120, 220], {...clamp, easing: Easing.inOut(Easing.quad)});

  const valueTxt = up(o.value || o.title || o.text || (Array.isArray(o.lines) ? o.lines[0] : "DATA"));
  const subTxt = up(o.label || o.sub || (Array.isArray(o.lines) && o.lines[1] ? o.lines[1] : ""));
  const badgeTxt = up(o.badge || "");

  const cardW = isLand ? 1020 : 860;
  const cardH = isLand ? 340 : 400;
  const cardX = Math.round((width - cardW) / 2);
  const cardY = Math.round(ZONE(isLand).sub - cardH - 36);
  const from = Math.round(((o && o.t0) || 0) * fps);

  const vLines = wrapLines([valueTxt], isLand ? 22 : 15).map((l) => l.replace(/^\*/, ""));
  const vSize = fitSize(vLines.reduce((a, b) => (a.length >= b.length ? a : b), ""), isLand ? 92 : 96, cardW * 0.64);

  return (
    <MotionStage dur={dur}>
      <div style={{
        position: "absolute", left: cardX, top: cardY, width: cardW, height: cardH,
        borderRadius: 28, overflow: "hidden",
        transform: `translateY(${(1 - entry) * 55 + bobY}px) scale(${0.92 + entry * 0.08})`,
        opacity: Math.min(1, entry * 2),
        background: "rgba(12,16,14,0.88)",
        border: "1.5px solid rgba(255,255,255,0.2)",
        boxShadow: "0 28px 70px rgba(0,0,0,0.7)",
      }}>
        <div style={{
          position: "absolute", left: 0, top: 28, bottom: 28, width: 8,
          borderRadius: 8, background: C.orange,
        }} />
        {glass ? (
          <div style={{position: "absolute", left: -cardX, top: -cardY, width, height}}>
            <OffthreadVideo src={staticFile(glass)} startFrom={from} style={{width, height, objectFit: "cover"}} />
          </div>
        ) : null}
        <div style={{
          position: "absolute", inset: 0,
          background: "linear-gradient(145deg, rgba(var(--d),0.82) 0%, rgba(10,14,12,0.92) 100%)",
        }} />

        <div style={{
          position: "absolute", top: -40, bottom: -40, width: 140,
          left: `${sweepX}%`,
          background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.14), transparent)",
          transform: "skewX(-22deg)",
        }} />

        <div style={{
          position: "relative", height: "100%", padding: "30px 44px 30px 56px", boxSizing: "border-box",
          display: "flex", flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 32,
        }}>
          <div style={{flex: "0 0 30%", minWidth: 0}}>
            {badgeTxt ? (
              <div style={{
                display: "inline-block", padding: "6px 18px", borderRadius: 999,
                background: C.orange, color: C.black,
                fontFamily: F_COND, fontWeight: 700, fontSize: 22, letterSpacing: 4,
                marginBottom: 16,
              }}>
                {badgeTxt}
              </div>
            ) : null}
            {subTxt ? (
              <WipeReveal>
                <div style={{
                  fontFamily: F_DISPLAY, fontWeight: 700, fontSize: isLand ? 26 : 30,
                  color: C.orange, letterSpacing: 1.5,
                }}>
                  {subTxt}
                </div>
              </WipeReveal>
            ) : null}
          </div>
          <div style={{flex: "1 1 70%", minWidth: 0}}>
            {vLines.map((ln, i) => (
              <WipeReveal key={i}>
                <div style={{
                  fontFamily: F_DISPLAY, fontWeight: 800,
                  fontSize: vSize, lineHeight: 1.12, color: C.cream,
                  letterSpacing: 1,
                }}>
                  {ln}
                </div>
              </WipeReveal>
            ))}
          </div>
        </div>
      </div>
    </MotionStage>
  );
};

const CameraBeat: React.FC<any> = ({o, dur}) => {
  const C = useC();
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const isLand = width > height;
  const Z = ZONE(isLand);

  const snap = Math.min(1, Math.max(0, spring({frame: f, fps, config: SPR_SNAP, durationInFrames: ENTER_FRAMES})));
  const pulse = 1 + Math.sin(f * 0.22) * 0.01;
  const label = up(o.label || o.text || o.kicker || "");
  const exitFade = interpolate(f, [Math.max(1, dur - ENTER_FRAMES), dur], [1, 0], clamp);

  const padX = isLand ? 120 : 64;
  const topY = Z.top + 20;
  const boxH = Z.bottom - Z.top - 40;
  const corner = 44;

  return (
    <MotionStage dur={dur} driftDir={0}>
      <div style={{
        position: "absolute", left: padX, right: padX, top: topY, height: boxH,
        transform: `scale(${(1.08 - snap * 0.08) * pulse})`,
        opacity: snap * 0.92 * exitFade,
      }}>
        <div style={{position: "absolute", left: 0, top: 0, width: corner, height: corner, borderTop: `5px solid ${C.orange}`, borderLeft: `5px solid ${C.orange}`}} />
        <div style={{position: "absolute", right: 0, top: 0, width: corner, height: corner, borderTop: `5px solid ${C.orange}`, borderRight: `5px solid ${C.orange}`}} />
        <div style={{position: "absolute", left: 0, bottom: 0, width: corner, height: corner, borderBottom: `5px solid ${C.orange}`, borderLeft: `5px solid ${C.orange}`}} />
        <div style={{position: "absolute", right: 0, bottom: 0, width: corner, height: corner, borderBottom: `5px solid ${C.orange}`, borderRight: `5px solid ${C.orange}`}} />

        {label ? (
          <>
            <div style={{
              position: "absolute", left: 20, top: 16,
              display: "flex", alignItems: "center", gap: 10,
              background: "rgba(12,16,14,0.82)", padding: "8px 16px", borderRadius: 10,
              border: "1px solid rgba(255,255,255,0.16)",
            }}>
              <div style={{
                width: 10, height: 10, borderRadius: "50%", background: C.orange,
                opacity: Math.sin(f * 0.35) > 0 ? 1 : 0.25,
              }} />
              <span style={{fontFamily: F_COND, fontWeight: 700, fontSize: 22, letterSpacing: 3, color: C.cream}}>
                {label}
              </span>
            </div>
            <div style={{
              position: "absolute", left: -30, top: 58,
              transform: "scale(0.28)", transformOrigin: "0 0",
              opacity: 0.9, pointerEvents: "none",
            }}>
              <PathCallout
                d="M 20 120 Q 200 20 400 90 T 720 60"
                color={C.orange}
                startFrame={6}
              />
            </div>
          </>
        ) : null}
      </div>
    </MotionStage>
  );
};

const Caps: React.FC<any> = ({cue, dur, fps, talkingHeadMode = null}) => {
  const C = useC();
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const isLand = width > height;
  const out = interpolate(f, [Math.max(1, dur - 4), dur], [1, 0], clamp);
  const inn = interpolate(f, [0, 4], [0, 1], clamp);
  const longest = Math.max(...cue.lines.map((ln: any[]) => ln.map((x: any) => x.w).join(" ").length), 1);
  const fs = Math.max(isLand ? 28 : 32, Math.min(isLand ? 40 : 50, (isLand ? 1400 : 840) / (longest * 0.66)));
  const lh = Math.round(fs * 1.3);
  return (
    <AbsoluteFill style={{fontFamily: F_DISPLAY, opacity: out * inn}}>
      <div style={{
        position: "absolute",
        left: talkingHeadMode === "corner" ? "6%" : "8%",
        width: talkingHeadMode === "corner" ? "56%" : "84%",
        bottom: talkingHeadMode === "corner"
          ? Math.round(height * 0.32)
          : talkingHeadMode === "hero" ? Math.round(height * 0.56) : height - ZONE(isLand).sub,
        display: "flex", justifyContent: "center",
      }}>
        <div style={{
          maxWidth: "100%", boxSizing: "border-box",
          display: "flex", flexDirection: "column", alignItems: "center", gap: 4, textAlign: "center",
        }}>
          {cue.lines.map((ln: any[], li: number) => (
            <div key={li} style={{display: "flex", justifyContent: "center", gap: fs * 0.28, whiteSpace: "nowrap"}}>
              {ln.map((wd: any, wi: number) => {
                const st = Math.round((wd.t0 - cue.s) * fps);
                const sp = spring({frame: f - st, fps, config: {damping: 18, stiffness: 240, mass: 0.55}});
                const pp = Math.min(1, Math.max(0, sp));
                return (
                  <div key={wi} style={{
                    fontWeight: 700, fontSize: fs, lineHeight: `${lh}px`,
                    color: wd.kw ? C.orange : "#FFFFFF",
                    opacity: f >= st ? Math.min(1, pp * 2.2) : 0,
                    transform: `translateY(${(1 - pp) * 8}px)`,
                    textShadow: SUB_SHADOW,
                  }}>{wd.w}</div>
                );
              })}
            </div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const RotoTypoWrapper: React.FC<any> = ({o, dur}) => {
  if (!o.rotoSrc || o._rotoDisabled) {
    return <KineticTypo o={{...o, type: "kinetic_typo"}} dur={dur} />;
  }
  return <RotoTypo o={o} dur={dur} />;
};

const REG: any = {
  roto_typo: RotoTypoWrapper,
  draw_on: DrawOn,
  stat_counter: StatCounter,
  kinetic_typo: KineticTypo,
  marker_quote: MarkerQuote,
  floating_card: FloatingCard,
  camera_beat: CameraBeat,
  big: KineticTypo,
  lower: MarkerQuote,
  quote: MarkerQuote,
  stat: StatCounter,
  list: FloatingCard,
  solid: KineticTypo,
  icon: CameraBeat,
  qmark: KineticTypo,
  map: CameraBeat,
};

const HEAVY_TYPES = ["kinetic_typo", "marker_quote", "roto_typo", "floating_card"];

const getTalkingHeadRanges = (overlays: any[], durationInFrames: number, fps: number) => {
  const heroRanges: [number, number][] = [];
  const cardRanges: [number, number][] = [];
  const boundaries = new Set<number>([0, durationInFrames]);

  overlays.forEach((overlay) => {
    const from = Math.max(0, Math.min(durationInFrames, Math.round(overlay.t0 * fps)));
    const to = Math.max(from, Math.min(durationInFrames, Math.round(overlay.t1 * fps)));
    if (to <= from) return;
    boundaries.add(from);
    boundaries.add(to);
    if (overlay._fixed || overlay._is_cta || overlay.type === "roto_typo") {
      heroRanges.push([from, to]);
    }
    if (overlay.type === "floating_card") cardRanges.push([from, to]);
  });

  const sorted = Array.from(boundaries).sort((a, b) => a - b);
  const ranges: {from: number; to: number; mode: "hero" | "corner"; blurred: boolean}[] = [];
  for (let index = 0; index < sorted.length - 1; index++) {
    const from = sorted[index];
    const to = sorted[index + 1];
    const mode = heroRanges.some(([start, end]) => from < end && to > start) ? "hero" : "corner";
    const blurred = mode === "hero" || cardRanges.some(([start, end]) => from < end && to > start);
    const previous = ranges[ranges.length - 1];
    if (previous && previous.to === from && previous.mode === mode && previous.blurred === blurred) {
      previous.to = to;
    } else {
      ranges.push({from, to, mode, blurred});
    }
  }
  return ranges;
};

export const Overlay: React.FC<any> = ({
  overlays = [],
  fps = 30,
  images = [],
  newsCards = [],
  captions = [],
  theme = null,
  glassSrc = null,
  applyGlobalRig = true,
  hasTalkingHead = false,
  rotoVideoFile = "",
  backdropVideoFile = "",
  durationInFrames = 300,
}) => {
  const C = useMemo(() => ({...DEFAULT_C, ...(theme && theme.hex ? theme.hex : {})}), [theme]);
  const vars: any = theme && theme.vars ? theme.vars : {};
  const cfg = useMemo(() => ({glass: glassSrc}), [glassSrc]);
  const isVox = theme && theme.name === "vox";
  const talkingHeadRanges = useMemo(
    () => getTalkingHeadRanges(overlays, durationInFrames, fps),
    [overlays, durationInFrames, fps],
  );

  const heavyRanges = overlays
    .filter((o: any) => HEAVY_TYPES.includes(o.type))
    .map((o: any) => [o.t0, o.t1] as [number, number]);

  const visibleCaptions = captions.filter((c: any) => {
    return !heavyRanges.some(
      ([t0, t1]) => c.s < t1 - 0.3 && c.e > t0 + 0.3
    );
  });

  const overlayLayer = (
    <CameraMotionBlur samples={6} shutterAngle={150}>
      {overlays.map((o: any, i: number) => {
        const from = Math.round(o.t0 * fps);
        const dur = Math.max(Math.round(3.8 * fps), Math.round((o.t1 - o.t0) * fps));
        const Comp = isVox && [
          "kinetic_typo", "marker_quote", "stat_counter", "floating_card", "camera_beat",
        ].includes(o.type) ? VoxDataCard : (REG[o.type] || KineticTypo);
        return (
          <Sequence key={i} from={from} durationInFrames={dur}>
            <Comp o={o} dur={dur} images={images} />
          </Sequence>
        );
      })}
    </CameraMotionBlur>
  );

  return (
    <ThemeCtx.Provider value={C}>
      <CfgCtx.Provider value={cfg}>
        <AbsoluteFill style={vars}>
          {hasTalkingHead && backdropVideoFile ? (
            <AnimatedBackdrop
              src={backdropVideoFile}
              durationInFrames={durationInFrames}
              blurredRanges={talkingHeadRanges
                .filter((range) => range.blurred)
                .map((range): [number, number] => [range.from, range.to])}
            />
          ) : null}
          {isVox ? <VoxPaperCanvas /> : null}
          {isVox ? newsCards.map((card: any, i: number) => (
            <Sequence key={"vox-news-" + i} from={Math.round(card.t0 * fps)} durationInFrames={Math.max(1, Math.round(card.dur * fps))}>
              <VoxNewsCard card={card} index={i} />
            </Sequence>
          )) : null}
          {applyGlobalRig ? (
            <CameraRig>{overlayLayer}</CameraRig>
          ) : (
            overlayLayer
          )}
          {hasTalkingHead ? talkingHeadRanges.map((range, index) => {
            const previousMode = index > 0 ? talkingHeadRanges[index - 1].mode : range.mode;
            return (
              <Sequence key={"talking-head-" + index} from={range.from} durationInFrames={range.to - range.from}>
                <TalkingHeadRoto
                  rotoVideoFile={rotoVideoFile}
                  mode={range.mode}
                  fromMode={previousMode}
                  startFrom={range.from}
                />
              </Sequence>
            );
          }) : null}
          {visibleCaptions.map((c: any, i: number) => {
            const from = Math.round(c.s * fps);
            const dur = Math.max(4, Math.round((c.e - c.s) * fps));
            const cueRange = talkingHeadRanges.find((range) => from >= range.from && from < range.to);
            return (
              <Sequence key={"c" + i} from={from} durationInFrames={dur}>
                <Caps
                  cue={c}
                  dur={dur}
                  fps={fps}
                  talkingHeadMode={hasTalkingHead && cueRange ? cueRange.mode : null}
                />
              </Sequence>
            );
          })}
        </AbsoluteFill>
      </CfgCtx.Provider>
    </ThemeCtx.Provider>
  );
};
"""


def prepare_remotion_project(
    remo_dir: str = "/tmp/remotion_overlay",
    is_long: bool = False,
    theme: str = "",
    roto_video_path: Optional[str] = None,
) -> None:
    out_w = 1920 if is_long else 1080
    out_h = 1080 if is_long else 1920

    files: Dict[str, str] = {
        "package.json": _PACKAGE_JSON,
        "tsconfig.json": _TSCONFIG_JSON,
        "src/index.ts": _INDEX_TS,
        "src/Root.tsx": _build_root_tsx(out_w, out_h),
        "src/Overlay.tsx": _OVERLAY_TSX,
        "src/AnimatedBackdrop.tsx": _ANIMATED_BACKDROP_TSX,
        "src/TalkingHeadRoto.tsx": _TALKING_HEAD_ROTO_TSX,
        "src/ClipperOverlay.tsx": _CLIPPER_OVERLAY_TSX,
    }

    for d in ("src", "public", "out"):
        os.makedirs(os.path.join(remo_dir, d), exist_ok=True)

    for rel, txt in files.items():
        full = os.path.join(remo_dir, rel)
        parent = os.path.dirname(full)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(txt)

    source_sfx = os.path.join(os.path.dirname(__file__), "public", "sfx")
    if os.path.isdir(source_sfx):
        shutil.copytree(
            source_sfx,
            os.path.join(remo_dir, "public", "sfx"),
            dirs_exist_ok=True,
        )

    # Salin 10 komponen modular & timeline.json jika tersedia
    repo_root = os.path.dirname(os.path.abspath(__file__))
    tpl_dir = os.path.join(repo_root, "remotion_templates")
    if os.path.isdir(tpl_dir):
        shutil.copytree(
            tpl_dir,
            os.path.join(remo_dir, "src", "modular"),
            dirs_exist_ok=True,
        )
    tl_src = os.path.join(repo_root, "public", "timeline.json")
    if os.path.isfile(tl_src):
        os.makedirs(os.path.join(remo_dir, "public"), exist_ok=True)
        shutil.copy2(tl_src, os.path.join(remo_dir, "public", "timeline.json"))

    if roto_video_path and os.path.isfile(roto_video_path):
        shutil.copy2(
            roto_video_path,
            os.path.join(remo_dir, "public", "roto_fg.webm"),
        )

    mode_label = "LONG 1920x1080" if is_long else "SHORT 1080x1920"
    theme_label = f", tema {theme}" if theme else ""
    print(f"[remotion_builder] Project ditulis ke {remo_dir} ({mode_label}{theme_label})")


__all__ = ["prepare_remotion_project"]