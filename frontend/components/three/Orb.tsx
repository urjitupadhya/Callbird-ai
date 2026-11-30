'use client';

import { useRef, useMemo, useEffect } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { GPUComputationRenderer } from 'three/examples/jsm/misc/GPUComputationRenderer.js';
import { useStory } from '@/lib/store';
import { getTierConfig } from '@/lib/tiers';
import {
  generateSphereTarget,
  generateWaveformTarget,
  generateShardsTarget,
  generatePhoneTarget,
  generateLogoTarget,
} from '@/lib/morph-targets';

// Load shaders as raw text
const velocityShader = `
uniform sampler2D uPositions;
uniform sampler2D uVelocity;
uniform sampler2D uFromTarget;
uniform sampler2D uToTarget;
uniform float uMorph;
uniform float uSpring;
uniform float uCurl;
uniform float uFreq;
uniform float uRepel;
uniform float uWind;
uniform float uTime;
uniform float uDelta;
uniform vec3 uPointer;
uniform float uScrollVel;

// Simplex noise (abbreviated for space - full version in velocity.glsl)
vec3 curl(vec3 p) {
  return vec3(sin(p.y), sin(p.z), sin(p.x)) * 0.5;
}

void main() {
  vec2 uv = gl_FragCoord.xy / resolution.xy;
  
  vec3 pos = texture2D(uPositions, uv).xyz;
  vec3 vel = texture2D(uVelocity, uv).xyz;
  
  vec3 targetFrom = texture2D(uFromTarget, uv).xyz;
  vec3 targetTo = texture2D(uToTarget, uv).xyz;
  vec3 target = mix(targetFrom, targetTo, uMorph);
  vec3 toTarget = (target - pos) * uSpring;
  
  vec3 curlForce = curl(pos * uFreq + vec3(0.0, 0.0, uTime * 0.15)) * uCurl;
  
  vec3 toPointer = pos - uPointer;
  float pointerDist = length(toPointer);
  vec3 repelForce = normalize(toPointer) * smoothstep(0.8, 0.0, pointerDist) * uRepel;
  
  vec3 windForce = vec3(0.0, uScrollVel * uWind, 0.0);
  
  vec3 force = toTarget + curlForce + repelForce + windForce;
  vel = (vel + force * uDelta) * 0.94;
  
  gl_FragColor = vec4(vel, 1.0);
}
`;

const positionShader = `
uniform sampler2D uPositions;
uniform sampler2D uVelocity;
uniform float uDelta;

void main() {
  vec2 uv = gl_FragCoord.xy / resolution.xy;
  
  vec3 pos = texture2D(uPositions, uv).xyz;
  vec3 vel = texture2D(uVelocity, uv).xyz;
  
  pos += vel * uDelta;
  
  gl_FragColor = vec4(pos, 1.0);
}
`;

const particleVertShader = `
uniform sampler2D uPositions;
uniform sampler2D uVelocity;
uniform float uTime;
uniform float uSize;
uniform float uTheme;
uniform vec3 uColorPrimary;
uniform vec3 uColorAccent;

varying vec3 vColor;
varying float vAlpha;

void main() {
  vec2 uv = position.xy;
  vec3 pos = texture2D(uPositions, uv).xyz;
  vec3 vel = texture2D(uVelocity, uv).xyz;
  
  float speed = length(vel);
  float brightness = 1.0 + speed * 2.0;
  
  vec3 darkColor = mix(uColorPrimary, uColorAccent, speed);
  vec3 lightColor = vec3(0.06, 0.46, 0.43);
  vec3 color = mix(darkColor, lightColor, uTheme);
  
  vColor = color * brightness;
  vAlpha = 1.0 - speed * 0.3;
  
  vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
  gl_Position = projectionMatrix * mvPosition;
  
  float depth = -mvPosition.z;
  gl_PointSize = uSize * (300.0 / depth);
}
`;

const particleFragShader = `
varying vec3 vColor;
varying float vAlpha;

void main() {
  vec2 center = gl_PointCoord - vec2(0.5);
  float dist = length(center);
  
  if (dist > 0.5) discard;
  
  float alpha = smoothstep(0.5, 0.2, dist) * vAlpha;
  
  gl_FragColor = vec4(vColor, alpha);
}
`;

/**
 * GPGPU Particle Orb - the protagonist
 * Morph states: 0=sphere, 1=phone, 2=waveform, 3=shards, 4=logo
 */
export default function Orb() {
  const { gl } = useThree();
  const { tier, progress } = useStory();
  const tierConfig = getTierConfig(tier);
  
  const meshRef = useRef<THREE.Points>(null);
  const gpuCompute = useRef<GPUComputationRenderer | null>(null);
  const velocityVariable = useRef<any>(null);
  const positionVariable = useRef<any>(null);
  
  const morphTargets = useRef<THREE.DataTexture[]>([]);
  const morphState = useRef({ from: 0, to: 0, progress: 0 });
  
  const pointer = useRef(new THREE.Vector3(0, 0, -10));
  
  // Initialize GPGPU compute renderer
  useMemo(() => {
    if (tier === 0 || tierConfig.particleCount === 0) return;
    
    const resolution = tierConfig.particleResolution;
    
    const compute = new GPUComputationRenderer(resolution, resolution, gl);
    gpuCompute.current = compute;
    
    morphTargets.current = [
      generateSphereTarget(resolution),
      generatePhoneTarget(resolution),
      generateWaveformTarget(resolution),
      generateShardsTarget(resolution),
      generateLogoTarget(resolution),
    ];
    
    const posTexture = compute.createTexture();
    const sphereData = morphTargets.current[0].image.data;
    for (let i = 0; i < sphereData.length; i++) {
      posTexture.image.data[i] = sphereData[i];
    }
    
    const velTexture = compute.createTexture();
    
    velocityVariable.current = compute.addVariable('textureVelocity', velocityShader, velTexture);
    positionVariable.current = compute.addVariable('texturePosition', positionShader, posTexture);
    
    compute.setVariableDependencies(velocityVariable.current, [positionVariable.current, velocityVariable.current]);
    compute.setVariableDependencies(positionVariable.current, [positionVariable.current, velocityVariable.current]);
    
    const velocityUniforms = velocityVariable.current.material.uniforms;
    velocityUniforms.uPositions = { value: null };
    velocityUniforms.uFromTarget = { value: morphTargets.current[0] };
    velocityUniforms.uToTarget = { value: morphTargets.current[0] };
    velocityUniforms.uMorph = { value: 0.0 };
    velocityUniforms.uSpring = { value: 0.008 };
    velocityUniforms.uCurl = { value: 0.0012 };
    velocityUniforms.uFreq = { value: 0.8 };
    velocityUniforms.uRepel = { value: 0.15 };
    velocityUniforms.uWind = { value: 0.002 };
    velocityUniforms.uTime = { value: 0 };
    velocityUniforms.uDelta = { value: 0 };
    velocityUniforms.uPointer = { value: pointer.current };
    velocityUniforms.uScrollVel = { value: 0 };
    
    const positionUniforms = positionVariable.current.material.uniforms;
    positionUniforms.uVelocity = { value: null };
    positionUniforms.uDelta = { value: 0 };
    
    const error = compute.init();
    if (error !== null) {
      console.error('GPUComputationRenderer error:', error);
    }
    
  }, [gl, tier, tierConfig]);
  
  const { geometry, material } = useMemo(() => {
    if (tier === 0 || tierConfig.particleCount === 0) {
      return { geometry: null, material: null };
    }
    
    const resolution = tierConfig.particleResolution;
    const size = resolution * resolution;
    
    const uvs = new Float32Array(size * 2);
    for (let i = 0; i < size; i++) {
      const u = (i % resolution) / resolution;
      const v = Math.floor(i / resolution) / resolution;
      uvs[i * 2 + 0] = u;
      uvs[i * 2 + 1] = v;
    }
    
    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.BufferAttribute(uvs, 2));
    
    const mat = new THREE.ShaderMaterial({
      uniforms: {
        uPositions: { value: null },
        uVelocity: { value: null },
        uTime: { value: 0 },
        uSize: { value: 3.0 },
        uTheme: { value: 0.0 },
        uColorPrimary: { value: new THREE.Color('#2DD4BF') },
        uColorAccent: { value: new THREE.Color('#FBBF24') },
      },
      vertexShader: particleVertShader,
      fragmentShader: particleFragShader,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    
    return { geometry: geom, material: mat };
  }, [tier, tierConfig]);
  
  useEffect(() => {
    let targetState = 0;
    if (progress > 0.086) {
      targetState = 2;
    }
    
    if (morphState.current.to !== targetState) {
      morphState.current.from = morphState.current.to;
      morphState.current.to = targetState;
      morphState.current.progress = 0;
    }
  }, [progress]);
  
  useFrame((state, delta) => {
    if (!gpuCompute.current || !velocityVariable.current || !positionVariable.current || !material) return;
    
    const compute = gpuCompute.current;
    const time = state.clock.elapsedTime;
    
    if (morphState.current.progress < 1.0) {
      morphState.current.progress += delta * 0.5;
    }
    
    const velocityUniforms = velocityVariable.current.material.uniforms;
    velocityUniforms.uTime.value = time;
    velocityUniforms.uDelta.value = Math.min(delta, 0.033);
    velocityUniforms.uFromTarget.value = morphTargets.current[morphState.current.from];
    velocityUniforms.uToTarget.value = morphTargets.current[morphState.current.to];
    velocityUniforms.uMorph.value = Math.min(morphState.current.progress, 1.0);
    velocityUniforms.uScrollVel.value = useStory.getState().velocity;
    
    const positionUniforms = positionVariable.current.material.uniforms;
    positionUniforms.uDelta.value = Math.min(delta, 0.033);
    
    compute.compute();
    
    material.uniforms.uPositions.value = compute.getCurrentRenderTarget(positionVariable.current).texture;
    material.uniforms.uVelocity.value = compute.getCurrentRenderTarget(velocityVariable.current).texture;
    material.uniforms.uTime.value = time;
    material.uniforms.uTheme.value = 0.0;
  });
  
  useEffect(() => {
    const handlePointerMove = (event: PointerEvent) => {
      const x = (event.clientX / window.innerWidth) * 2 - 1;
      const y = -(event.clientY / window.innerHeight) * 2 + 1;
      pointer.current.set(x * 5, y * 5, 0);
    };
    
    window.addEventListener('pointermove', handlePointerMove);
    return () => window.removeEventListener('pointermove', handlePointerMove);
  }, []);
  
  if (!geometry || !material) {
    return null;
  }
  
  return (
    <points ref={meshRef} geometry={geometry} material={material} />
  );
}
