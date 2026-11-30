/**
 * GPU tier detection and performance budgets
 */

import { getGPUTier } from 'detect-gpu';

export type Tier = 0 | 1 | 2 | 3;

export interface TierConfig {
  tier: Tier;
  particleCount: number;
  particleResolution: number;
  dpr: number;
  postProcessing: {
    ssao: boolean;
    dofQuality: 'off' | 'low' | 'high';
    bloomMips: number;
  };
  glassQuality: 'opaque' | 'physical' | 'transmission';
}

export const TIER_CONFIGS: Record<Tier, TierConfig> = {
  0: {
    tier: 0,
    particleCount: 0,
    particleResolution: 0,
    dpr: 1,
    postProcessing: {
      ssao: false,
      dofQuality: 'off',
      bloomMips: 3,
    },
    glassQuality: 'opaque',
  },
  1: {
    tier: 1,
    particleCount: 16384, // 128x128
    particleResolution: 128,
    dpr: 1.25,
    postProcessing: {
      ssao: false,
      dofQuality: 'off',
      bloomMips: 4,
    },
    glassQuality: 'opaque',
  },
  2: {
    tier: 2,
    particleCount: 65536, // 256x256
    particleResolution: 256,
    dpr: 1.5,
    postProcessing: {
      ssao: false,
      dofQuality: 'low',
      bloomMips: 5,
    },
    glassQuality: 'physical',
  },
  3: {
    tier: 3,
    particleCount: 262144, // 512x512
    particleResolution: 512,
    dpr: 1.75,
    postProcessing: {
      ssao: true,
      dofQuality: 'high',
      bloomMips: 6,
    },
    glassQuality: 'transmission',
  },
};

let currentTier: Tier = 2;
let frameTimeAccumulator: number[] = [];
const MAX_FRAME_TIME_SAMPLES = 120; // 2 seconds at 60fps
const FRAME_TIME_THRESHOLD = 18; // ms

export async function detectTier(): Promise<Tier> {
  try {
    const gpuTier = await getGPUTier({
      glContext: undefined,
      mobileTiers: [0, 15, 30, 60],
      desktopTiers: [0, 15, 30, 60],
      override: {
        renderer: undefined,
      },
    });

    // Map GPU tier to our tiers
    if (gpuTier.tier === 0) return 0;
    if (gpuTier.tier === 1) return 1;
    if (gpuTier.tier === 2) return 2;
    return 3;
  } catch (err) {
    console.warn('GPU detection failed, defaulting to tier 2', err);
    return 2;
  }
}

export function getTierConfig(tier: Tier): TierConfig {
  return TIER_CONFIGS[tier];
}

export function getCurrentTier(): Tier {
  return currentTier;
}

export function setCurrentTier(tier: Tier): void {
  currentTier = tier;
}

/**
 * Runtime governor: monitor frame times and drop tier if performance degrades
 */
export function recordFrameTime(deltaMs: number): boolean {
  frameTimeAccumulator.push(deltaMs);
  
  if (frameTimeAccumulator.length > MAX_FRAME_TIME_SAMPLES) {
    frameTimeAccumulator.shift();
  }

  // Check if we should drop tier (after collecting enough samples)
  if (frameTimeAccumulator.length >= MAX_FRAME_TIME_SAMPLES) {
    const avgFrameTime = frameTimeAccumulator.reduce((a, b) => a + b, 0) / frameTimeAccumulator.length;
    
    if (avgFrameTime > FRAME_TIME_THRESHOLD && currentTier > 1) {
      console.warn(`Frame time ${avgFrameTime.toFixed(2)}ms exceeds threshold, dropping tier ${currentTier} → ${currentTier - 1}`);
      currentTier = (currentTier - 1) as Tier;
      frameTimeAccumulator = []; // Reset
      return true; // Signal tier drop
    }
  }

  return false;
}

export function resetFrameTimeMonitor(): void {
  frameTimeAccumulator = [];
}
