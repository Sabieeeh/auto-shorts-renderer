import { useCurrentFrame } from 'remotion';
import { VOX } from './theme';

export const useStepped = (startFrame: number, durationFrames: number): number => {
  const frame = useCurrentFrame();
  const local = frame - startFrame;
  if (local < 0) return 0;
  const totalSteps = Math.max(Math.floor(durationFrames / VOX.stepFrames), 1);
  const currentStep = Math.min(Math.floor(local / VOX.stepFrames), totalSteps);
  return currentStep / totalSteps;
};
