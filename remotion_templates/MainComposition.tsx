import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Sequence,
  staticFile,
  useVideoConfig,
} from 'remotion';
import { DirectorTimeline, SceneItem } from './types/timeline';
import { HookOpener } from './components/HookOpener';
import { StatCallout } from './components/StatCallout';
import { DocumentHighlighter } from './components/DocumentHighlighter';
import { TimelineProgression } from './components/TimelineProgression';
import { EditorialQuote } from './components/EditorialQuote';
import { FastCutBurst } from './components/FastCutBurst';
import { FramedMediaCard } from './components/FramedMediaCard';
import { SplitComparison } from './components/SplitComparison';
import { KineticKeywordWall } from './components/KineticKeywordWall';
import { SoftProductSpotlight } from './components/SoftProductSpotlight';
import { WordSyncCaption } from './components/WordSyncCaption';

interface MainCompositionProps {
  timeline: DirectorTimeline;
  audioSrc?: string;
}

const renderSceneComponent = (scene: SceneItem) => {
  const mergedProps = { ...scene.props, sfx: scene.sfx };
  switch (scene.component) {
    case 'HookOpener':
      return <HookOpener {...(mergedProps as any)} />;
    case 'StatCallout':
      return <StatCallout {...(mergedProps as any)} />;
    case 'DocumentHighlighter':
      return <DocumentHighlighter {...(mergedProps as any)} />;
    case 'TimelineProgression':
      return <TimelineProgression {...(mergedProps as any)} />;
    case 'EditorialQuote':
      return <EditorialQuote {...(mergedProps as any)} />;
    case 'FastCutBurst':
      return <FastCutBurst {...(mergedProps as any)} />;
    case 'FramedMediaCard':
      return <FramedMediaCard {...(mergedProps as any)} />;
    case 'SplitComparison':
      return <SplitComparison {...(mergedProps as any)} />;
    case 'KineticKeywordWall':
      return <KineticKeywordWall {...(mergedProps as any)} />;
    case 'SoftProductSpotlight':
      return <SoftProductSpotlight {...(mergedProps as any)} />;
    default:
      return <HookOpener {...(mergedProps as any)} />;
  }
};

export const MainComposition: React.FC<MainCompositionProps> = ({
  timeline,
  audioSrc,
}) => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: '#090D16' }}>
      {audioSrc && (
        <Audio
          src={audioSrc.startsWith('http') ? audioSrc : staticFile(audioSrc)}
        />
      )}

      {timeline.scenes.map((scene, idx) => {
        const fromFrame = Math.max(0, Math.round(scene.start_sec * fps));
        const durationFrames = Math.max(
          30,
          Math.round((scene.end_sec - scene.start_sec) * fps)
        );
        return (
          <Sequence
            key={scene.id || `scene-${idx}`}
            from={fromFrame}
            durationInFrames={durationFrames}
          >
            {renderSceneComponent(scene)}
          </Sequence>
        );
      })}

      {/* Lapisan Subtitle Kata-per-Kata Whisper di Paling Atas */}
      <WordSyncCaption words={timeline.words || []} />
    </AbsoluteFill>
  );
};
