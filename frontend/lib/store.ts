/**
 * Zustand store: single source of truth for story state
 */

import { create } from 'zustand';

interface StoryState {
  progress: number;
  velocity: number;
  scene: number;
  tier: 0 | 1 | 2 | 3;
  reducedMotion: boolean;
  soundOn: boolean;
  
  setProgress: (progress: number) => void;
  setVelocity: (velocity: number) => void;
  setScene: (scene: number) => void;
  setTier: (tier: 0 | 1 | 2 | 3) => void;
  setReducedMotion: (enabled: boolean) => void;
  setSoundOn: (on: boolean) => void;
}

export const useStory = create<StoryState>((set) => ({
  progress: 0,
  velocity: 0,
  scene: 1,
  tier: 2,
  reducedMotion: false,
  soundOn: false,
  
  setProgress: (progress) => set({ progress }),
  setVelocity: (velocity) => set({ velocity }),
  setScene: (scene) => set({ scene }),
  setTier: (tier) => set({ tier }),
  setReducedMotion: (enabled) => set({ reducedMotion: enabled }),
  setSoundOn: (on) => set({ soundOn: on }),
}));
