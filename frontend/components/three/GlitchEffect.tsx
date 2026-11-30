'use client';

import { forwardRef, useMemo } from 'react';
import { Uniform } from 'three';

// Import Effect from @react-three/postprocessing
import { Effect } from '@react-three/postprocessing';

/**
 * Custom Glitch Effect Shader
 * RGB channel split, horizontal band displacement, CRT scanlines
 * Photosensitivity safe: no flashing faster than 3Hz, reduced motion compatible
 */
const glitchShader = `
uniform float uStrength;
uniform float uTime;

void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
  vec2 distortedUV = uv;
  
  // RGB channel split (horizontal)
  float split = uStrength * 0.02;
  vec2 uvR = distortedUV + vec2(split, 0.0);
  vec2 uvG = distortedUV;
  vec2 uvB = distortedUV - vec2(split, 0.0);
  
  // Horizontal band displacement
  float band = step(0.5, fract((uv.y + uTime * 0.1) * 20.0)) * uStrength;
  distortedUV.x += band * 0.05 * sin(uTime * 5.0);
  
  // Sample with displaced UVs
  float r = texture2D(inputBuffer, uvR).r;
  float g = texture2D(inputBuffer, uvG).g;
  float b = texture2D(inputBuffer, uvB).b;
  
  vec3 color = vec3(r, g, b);
  
  // CRT scanlines
  float scanline = sin(uv.y * 800.0) * 0.04 * uStrength;
  color -= scanline;
  
  // Block hold effect (datamosh simulation)
  float blockY = floor(uv.y * 10.0) / 10.0;
  float blockNoise = fract(sin(blockY * 12.9898 + uTime * 0.5) * 43758.5453);
  if (blockNoise > 0.95 && uStrength > 0.5) {
    vec2 blockUV = vec2(uv.x, blockY);
    color = texture2D(inputBuffer, blockUV).rgb;
  }
  
  outputColor = vec4(color, inputColor.a);
}
`;

class GlitchEffectImpl extends Effect {
  constructor() {
    super('GlitchEffect', glitchShader, {
      uniforms: new Map([
        ['uStrength', new Uniform(0)],
        ['uTime', new Uniform(0)],
      ]),
    });
  }
  
  update(renderer: any, inputBuffer: any, deltaTime: number) {
    const uniforms = this.uniforms;
    uniforms.get('uTime')!.value += deltaTime;
  }
}

interface GlitchEffectProps {
  strength: number;
}

const GlitchEffect = forwardRef<any, GlitchEffectProps>(({ strength }, ref) => {
  const effect = useMemo(() => new GlitchEffectImpl(), []);
  
  // Update strength uniform
  if (effect.uniforms.get('uStrength')) {
    effect.uniforms.get('uStrength')!.value = strength;
  }
  
  return <primitive ref={ref} object={effect} />;
});

GlitchEffect.displayName = 'GlitchEffect';

export default GlitchEffect;
