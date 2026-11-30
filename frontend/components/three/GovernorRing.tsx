'use client';

import { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { useStory } from '@/lib/store';

/**
 * Governor Ring - appears in Scene 7+ to visually constrain the orb
 * Increases spring constant in velocity shader when present
 */
export default function GovernorRing() {
  const { scene } = useStory();
  const ringRef = useRef<THREE.Mesh>(null);
  
  const isActive = scene >= 7;
  
  useFrame((state) => {
    if (!ringRef.current) return;
    
    // Fade in/out
    const targetOpacity = isActive ? 0.8 : 0;
    (ringRef.current.material as any).opacity += (targetOpacity - (ringRef.current.material as any).opacity) * 0.05;
    
    // Slow rotation
    ringRef.current.rotation.y = state.clock.elapsedTime * 0.1;
    ringRef.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.2) * 0.1;
  });
  
  return (
    <mesh ref={ringRef} rotation={[Math.PI / 2, 0, 0]}>
      <torusGeometry args={[4, 0.08, 16, 64]} />
      <meshBasicMaterial
        color="#2DD4BF"
        transparent
        opacity={0}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
}
