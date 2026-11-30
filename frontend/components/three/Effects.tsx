'use client';

import { useRef, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import { EffectComposer, Bloom, DepthOfField, ChromaticAberration, Vignette, Noise, Glitch } from '@react-three/postprocessing';
import { useStory } from '@/lib/store';
import { getTierConfig } from '@/lib/tiers';

/**
 * Post-processing effects stack
 * Tier-gated and velocity-driven
 */
export default function Effects() {
  const { tier, velocity, scene, reducedMotion } = useStory();
  const tierConfig = getTierConfig(tier);
  
  const velocitySmear = useRef(0);
  const glitchStrength = useRef(0);
  
  // Determine if glitch should be active (Scenes 4-5)
  const isGlitchScene = scene >= 4 && scene <= 5;
  
  useFrame((state, delta) => {
    // Velocity-driven smear (radial blur simulation via chromatic aberration)
    const targetSmear = Math.min(Math.abs(velocity) * 0.002, 0.35);
    velocitySmear.current += (targetSmear - velocitySmear.current) * 0.1;
    
    // Glitch strength ramps in Scene 4, holds in Scene 5, cuts to zero in Scene 6
    if (scene === 4) {
      // Ramp up glitch
      glitchStrength.current = Math.min(glitchStrength.current + delta * 0.5, 1.0);
    } else if (scene === 5) {
      // Hold glitch
      glitchStrength.current = 1.0;
    } else {
      // Cut glitch
      glitchStrength.current = 0;
    }
  });
  
  if (tier === 0 || tier === 1) {
    // No post-processing on low tiers
    return null;
  }
  
  const Composer = EffectComposer as any;
  
  return (
    <Composer>
      {/* Bloom - emissive particles */}
      <Bloom
        intensity={1.5}
        luminanceThreshold={0.8}
        luminanceSmoothing={0.9}
        mipmapBlur
        levels={tierConfig.postProcessing.bloomMips}
      />
      
      {/* Depth of Field - tier 2+ */}
      {tierConfig.postProcessing.dofQuality !== 'off' ? (
        <DepthOfField
          focusDistance={0.02}
          focalLength={0.05}
          bokehScale={tierConfig.postProcessing.dofQuality === 'high' ? 2 : 1}
        />
      ) : null}
      
      {/* Chromatic Aberration - velocity smear */}
      <ChromaticAberration
        {...({
          offset: [velocitySmear.current * 0.001, velocitySmear.current * 0.001],
          radialModulation: false,
          modulationOffset: 0
        } as any)}
      />
      
      {/* Glitch Effect - Scenes 4-5 only */}
      {isGlitchScene && !reducedMotion ? (
        <Glitch
          {...({
            delay: [0.5, 1.5],
            duration: [0.1, 0.3],
            strength: [0.1, 0.3],
            active: glitchStrength.current > 0
          } as any)}
        />
      ) : null}
      
      {/* Vignette */}
      <Vignette
        offset={0.3}
        darkness={0.5}
      />
      
      {/* Film Grain */}
      <Noise
        opacity={0.04}
      />
    </Composer>
  );
}
