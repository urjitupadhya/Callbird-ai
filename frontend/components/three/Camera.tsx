'use client';

import { useRef, useMemo, useEffect } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { useStory } from '@/lib/store';
import { SCENES } from '@/content/scenes';
import { damp as dampValue } from 'maath/easing';

/**
 * Camera system with spline path and scene-based control
 */
export default function Camera() {
  const { camera } = useThree();
  const { progress, velocity, reducedMotion } = useStory();
  
  const positionCurve = useRef<THREE.CatmullRomCurve3 | null>(null);
  const lookAtCurve = useRef<THREE.CatmullRomCurve3 | null>(null);
  const targetT = useRef(0);
  const currentT = useRef(0);
  const currentFov = useRef(40);
  const currentRoll = useRef(0);
  
  // Generate camera paths from scene data
  useMemo(() => {
    // Position control points - expanded for Phase 3
    const positionPoints = [
      new THREE.Vector3(0, 0, 12),     // Scene 1: close to orb
      new THREE.Vector3(0, 2, 18),     // Scene 2: pull back
      new THREE.Vector3(-5, 1, 15),    // Scene 3: side view waveform
      new THREE.Vector3(3, -2, 13),    // Scene 4: angled for glitch
      new THREE.Vector3(-3, 0, 14),    // Scene 5: failures
      new THREE.Vector3(0, 3, 16),     // Scene 6: trench coat
      new THREE.Vector3(0, 0, 10),     // Scene 7: resolution (close, governor ring)
      new THREE.Vector3(-4, 1, 13),    // Scene 8: two minds (split view prep)
      new THREE.Vector3(0, 2, 20),     // Scene 9: pillars (wide view)
      new THREE.Vector3(2, 0, 12),     // Scene 10: voice studio
      // More points for Phase 4+
    ];
    
    // Look-at control points
    const lookAtPoints = [
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, -0.5, 0),   // Scene 4: look down at shards
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 0.5, 0),
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 1, -3),     // Scene 9: look at pillars
      new THREE.Vector3(0, 0, 0),
    ];
    
    positionCurve.current = new THREE.CatmullRomCurve3(positionPoints, false, 'centripetal', 0.5);
    lookAtCurve.current = new THREE.CatmullRomCurve3(lookAtPoints, false, 'centripetal', 0.5);
  }, []);
  
  // Get current scene's camera settings
  const currentScene = useMemo(() => {
    const scrollVh = progress * 3470;
    return SCENES.find(s => scrollVh >= s.startVh && scrollVh < s.endVh) || SCENES[0];
  }, [progress]);
  
  useFrame((state, delta) => {
    if (!positionCurve.current || !lookAtCurve.current) return;
    
    // Manual damping (lerp) instead of maath's damp which requires mutable objects
    const smoothing = 1 - Math.pow(0.001, delta);
    
    // Damp target T to progress (smooth follow)
    targetT.current = currentScene.camera.spline;
    currentT.current += (targetT.current - currentT.current) * smoothing * 6;
    
    // Get position and look-at from curves
    const position = positionCurve.current.getPointAt(Math.min(currentT.current, 1));
    const lookAt = lookAtCurve.current.getPointAt(Math.min(currentT.current, 1));
    
    // Apply position
    camera.position.copy(position);
    camera.lookAt(lookAt);
    
    // Animate FOV
    const targetFov = currentScene.camera.fov;
    currentFov.current += (targetFov - currentFov.current) * smoothing * 4;
    (camera as any).fov = currentFov.current;
    camera.updateProjectionMatrix();
    
    // Apply roll (respect reduced motion)
    if (!reducedMotion) {
      const targetRoll = currentScene.camera.roll * (Math.PI / 180);
      currentRoll.current += (targetRoll - currentRoll.current) * smoothing * 4;
      
      // Add subtle handheld noise scaled by velocity
      const noise = (Math.sin(state.clock.elapsedTime * 3) * 0.002 + Math.cos(state.clock.elapsedTime * 4.2) * 0.0015) * Math.abs(velocity) * 0.5;
      
      camera.rotation.z = currentRoll.current + noise;
    } else {
      camera.rotation.z = 0;
    }
  });
  
  return null;
}
