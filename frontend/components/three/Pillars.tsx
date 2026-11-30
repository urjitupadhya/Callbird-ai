'use client';

import { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { useStory } from '@/lib/store';
import { Text } from '@react-three/drei';

/**
 * Four Pillars - Scene 9
 * Voice, Governed Brain, Policy Engine, Ledger & Operator Desk
 */
export default function Pillars() {
  const { scene } = useStory();
  const groupRef = useRef<THREE.Group>(null);
  
  const isActive = scene === 9;
  
  const pillars = [
    { pos: [-6, 0, -3], icon: '🎙️', label: 'Voice' },
    { pos: [-2, 0, -3], icon: '🧠', label: 'Governed\nBrain' },
    { pos: [2, 0, -3], icon: '🔒', label: 'Policy\nEngine' },
    { pos: [6, 0, -3], icon: '📜', label: 'Ledger &\nDesk' },
  ];
  
  useFrame(() => {
    if (!groupRef.current) return;
    
    const targetOpacity = isActive ? 1 : 0;
    groupRef.current.children.forEach((child) => {
      if (child instanceof THREE.Mesh && child.material) {
        const mat = child.material as THREE.MeshStandardMaterial;
        mat.opacity += (targetOpacity - mat.opacity) * 0.05;
      }
    });
  });
  
  return (
    <group ref={groupRef}>
      {pillars.map((pillar, i) => (
        <group key={i} position={pillar.pos as [number, number, number]}>
          {/* Pillar monolith */}
          <mesh position={[0, 2, 0]}>
            <boxGeometry args={[1.5, 4, 0.3]} />
            <meshStandardMaterial
              color="#0B1020"
              transparent
              opacity={0}
              emissive="#2DD4BF"
              emissiveIntensity={0.3}
              metalness={0.8}
              roughness={0.2}
            />
          </mesh>
          
          {/* Label */}
          <Text
            position={[0, 4.5, 0]}
            fontSize={0.3}
            color="#2DD4BF"
            anchorX="center"
            anchorY="middle"
            outlineWidth={0.02}
            outlineColor="#000000"
          >
            {pillar.label}
          </Text>
        </group>
      ))}
    </group>
  );
}
