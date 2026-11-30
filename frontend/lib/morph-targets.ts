/**
 * Generate morph target textures for orb states
 */

import * as THREE from 'three';

export function generateSphereTarget(resolution: number): THREE.DataTexture {
  const size = resolution * resolution;
  const data = new Float32Array(size * 4);
  
  // Fibonacci sphere distribution
  const goldenRatio = (1 + Math.sqrt(5)) / 2;
  
  for (let i = 0; i < size; i++) {
    const t = i / size;
    const phi = Math.acos(1 - 2 * t);
    const theta = 2 * Math.PI * i / goldenRatio;
    
    const radius = 3.0;
    const x = radius * Math.sin(phi) * Math.cos(theta);
    const y = radius * Math.sin(phi) * Math.sin(theta);
    const z = radius * Math.cos(phi);
    
    const idx = i * 4;
    data[idx + 0] = x;
    data[idx + 1] = y;
    data[idx + 2] = z;
    data[idx + 3] = 1.0;
  }
  
  const texture = new THREE.DataTexture(
    data,
    resolution,
    resolution,
    THREE.RGBAFormat,
    THREE.FloatType
  );
  texture.needsUpdate = true;
  
  return texture;
}

export function generateWaveformTarget(resolution: number): THREE.DataTexture {
  const size = resolution * resolution;
  const data = new Float32Array(size * 4);
  
  // 3D waveform ribbon (sine sum)
  for (let i = 0; i < size; i++) {
    const t = (i / size) * Math.PI * 4;
    const u = (i % resolution) / resolution;
    
    const radius = 2.0 + Math.sin(t * 2) * 0.5;
    const height = Math.sin(t * 3) * 1.5;
    
    const x = Math.cos(t) * radius;
    const y = height + (u - 0.5) * 0.3;
    const z = Math.sin(t) * radius;
    
    const idx = i * 4;
    data[idx + 0] = x;
    data[idx + 1] = y;
    data[idx + 2] = z;
    data[idx + 3] = 1.0;
  }
  
  const texture = new THREE.DataTexture(
    data,
    resolution,
    resolution,
    THREE.RGBAFormat,
    THREE.FloatType
  );
  texture.needsUpdate = true;
  
  return texture;
}

export function generateShardsTarget(resolution: number): THREE.DataTexture {
  const size = resolution * resolution;
  const data = new Float32Array(size * 4);
  
  // Voronoi shards (scattered from cell centers)
  const cellCount = 12;
  const cells: THREE.Vector3[] = [];
  
  // Generate cell centers
  for (let i = 0; i < cellCount; i++) {
    cells.push(new THREE.Vector3(
      (Math.random() - 0.5) * 4,
      (Math.random() - 0.5) * 4,
      (Math.random() - 0.5) * 4
    ));
  }
  
  for (let i = 0; i < size; i++) {
    // Find closest cell
    const pos = new THREE.Vector3(
      (Math.random() - 0.5) * 5,
      (Math.random() - 0.5) * 5,
      (Math.random() - 0.5) * 5
    );
    
    let closestDist = Infinity;
    let closestCell = cells[0];
    
    for (const cell of cells) {
      const dist = pos.distanceTo(cell);
      if (dist < closestDist) {
        closestDist = dist;
        closestCell = cell;
      }
    }
    
    // Scatter outward from cell along normal
    const normal = pos.clone().sub(closestCell).normalize();
    const scatter = closestCell.clone().add(normal.multiplyScalar(Math.random() * 1.5 + 0.5));
    
    const idx = i * 4;
    data[idx + 0] = scatter.x;
    data[idx + 1] = scatter.y;
    data[idx + 2] = scatter.z;
    data[idx + 3] = 1.0;
  }
  
  const texture = new THREE.DataTexture(
    data,
    resolution,
    resolution,
    THREE.RGBAFormat,
    THREE.FloatType
  );
  texture.needsUpdate = true;
  
  return texture;
}

export function generatePhoneTarget(resolution: number): THREE.DataTexture {
  const size = resolution * resolution;
  const data = new Float32Array(size * 4);
  
  // Phone silhouette (rounded rectangle)
  for (let i = 0; i < size; i++) {
    const u = (i % resolution) / resolution;
    const v = Math.floor(i / resolution) / resolution;
    
    // Centered, scaled
    const x = (u - 0.5) * 1.5;
    const y = (v - 0.5) * 3.5;
    const z = 0;
    
    // Add depth for rounded corners
    const cornerDist = Math.max(Math.abs(x) - 0.6, Math.abs(y) - 1.5);
    const depth = cornerDist > 0 ? -cornerDist * 0.5 : 0;
    
    const idx = i * 4;
    data[idx + 0] = x;
    data[idx + 1] = y;
    data[idx + 2] = z + depth;
    data[idx + 3] = 1.0;
  }
  
  const texture = new THREE.DataTexture(
    data,
    resolution,
    resolution,
    THREE.RGBAFormat,
    THREE.FloatType
  );
  texture.needsUpdate = true;
  
  return texture;
}

export function generateLogoTarget(resolution: number): THREE.DataTexture {
  const size = resolution * resolution;
  const data = new Float32Array(size * 4);
  
  // Simple bird shape (will be replaced with actual logo sampling in later phase)
  // For now: abstract bird-like form
  for (let i = 0; i < size; i++) {
    const t = (i / size) * Math.PI * 2;
    const r = 2.0 + Math.abs(Math.sin(t * 3)) * 0.8;
    
    const x = Math.cos(t) * r;
    const y = Math.sin(t) * r * 0.7 + Math.sin(t * 5) * 0.3;
    const z = Math.sin(t * 2) * 0.5;
    
    const idx = i * 4;
    data[idx + 0] = x;
    data[idx + 1] = y;
    data[idx + 2] = z;
    data[idx + 3] = 1.0;
  }
  
  const texture = new THREE.DataTexture(
    data,
    resolution,
    resolution,
    THREE.RGBAFormat,
    THREE.FloatType
  );
  texture.needsUpdate = true;
  
  return texture;
}
