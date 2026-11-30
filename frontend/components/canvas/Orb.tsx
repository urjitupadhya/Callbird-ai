'use client';

import { useRef, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

export default function Orb() {
  const orbRef = useRef<THREE.Group>(null);
  const particlesRef = useRef<THREE.Points>(null);

  // Distribute ethereal stardust particles across screen depth
  const particles = useMemo(() => {
    const count = 3500;
    const positions = new Float32Array(count * 3);
    
    for (let i = 0; i < count; i++) {
      // Wide cinematic distribution
      positions[i * 3] = (Math.random() - 0.5) * 24;     // X: wide spread
      positions[i * 3 + 1] = (Math.random() - 0.5) * 14; // Y: height spread
      positions[i * 3 + 2] = (Math.random() - 0.5) * 10; // Z: depth spread
    }
    
    return positions;
  }, []);

  useFrame(({ clock }) => {
    if (!particlesRef.current) return;
    const time = clock.getElapsedTime();

    // Gentle ambient drift
    const positions = particlesRef.current.geometry.attributes.position.array as Float32Array;
    for (let i = 0; i < positions.length; i += 3) {
      const x = positions[i];
      const z = positions[i + 2];
      
      // Subtle organic floating drift
      positions[i + 1] += Math.sin(time * 0.8 + x * 0.5) * 0.003;
    }
    particlesRef.current.geometry.attributes.position.needsUpdate = true;
  });

  return (
    <group ref={orbRef}>
      {/* Delicate ambient neural stardust */}
      <points ref={particlesRef}>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={particles.length / 3}
            array={particles}
            itemSize={3}
          />
        </bufferGeometry>
        <pointsMaterial
          size={0.035}
          color="#06B6D4"
          transparent
          opacity={0.5}
          sizeAttenuation
          blending={THREE.AdditiveBlending}
        />
      </points>
    </group>
  );
}
