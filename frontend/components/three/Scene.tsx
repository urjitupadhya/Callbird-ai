'use client';

import { Canvas } from '@react-three/fiber';
import { useStory } from '@/lib/store';
import { getTierConfig } from '@/lib/tiers';
import Camera from './Camera';
import Orb from './Orb';
import Effects from './Effects';
import GovernorRing from './GovernorRing';
import Pillars from './Pillars';

/**
 * Main Three.js scene
 */
export default function Scene() {
  const { tier, scene } = useStory();
  const tierConfig = getTierConfig(tier);
  
  if (tier === 0) {
    // Static story mode only
    return null;
  }
  
  // Crimson fog in glitch scenes
  const fogColor = (scene >= 4 && scene <= 5) ? '#2A0A0D' : '#05070D';
  
  return (
    <div className="canvas-container" aria-hidden="true">
      <Canvas
        dpr={[1, tierConfig.dpr]}
        gl={{
          antialias: true,
          alpha: true,
          powerPreference: 'high-performance',
        }}
        camera={{
          position: [0, 0, 12],
          fov: 40,
          near: 0.1,
          far: 200,
        }}
      >
        {/* Lighting - shifts crimson in glitch scenes */}
        <ambientLight intensity={0.2} />
        <pointLight 
          position={[10, 10, 10]} 
          intensity={0.5} 
          color={scene >= 4 && scene <= 5 ? '#F43F5E' : '#2DD4BF'} 
        />
        <pointLight 
          position={[-10, -10, -10]} 
          intensity={0.3} 
          color="#FBBF24" 
        />
        
        {/* Fog - transitions to crimson */}
        <fog attach="fog" args={[fogColor, 10, 50]} />
        
        {/* Camera controller */}
        <Camera />
        
        {/* GPGPU Orb */}
        <Orb />
        
        {/* Governor Ring (Scene 7+) */}
        <GovernorRing />
        
        {/* Four Pillars (Scene 9) */}
        <Pillars />
        
        {/* Post-processing effects */}
        <Effects />
      </Canvas>
    </div>
  );
}
