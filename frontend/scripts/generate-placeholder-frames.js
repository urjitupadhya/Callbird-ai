/**
 * Generate Placeholder Frames
 * 
 * Creates placeholder canvas frames for development/testing before
 * real Google-generated images are available. Each frame is a gradient
 * with frame number overlay.
 * 
 * Usage: node scripts/generate-placeholder-frames.js <clip-name> <frame-count>
 */

const fs = require('fs');
const path = require('path');
const { createCanvas } = require('canvas');

const clipName = process.argv[2] || 'clip-01-signal';
const frameCount = parseInt(process.argv[3] || '30', 10);

const OUTPUT_DIR = path.join(__dirname, '../public/cinematic', clipName);
const WIDTH = 1920;
const HEIGHT = 1080;

// Ensure output directory exists
if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}

console.log(`Generating ${frameCount} placeholder frames for ${clipName}...`);

for (let i = 0; i < frameCount; i++) {
  const canvas = createCanvas(WIDTH, HEIGHT);
  const ctx = canvas.getContext('2d');
  
  // Calculate progress through sequence (0 to 1)
  const progress = i / (frameCount - 1);
  
  // Create gradient background (dark blue to lighter blue)
  const gradient = ctx.createLinearGradient(0, 0, 0, HEIGHT);
  const startColor = interpolateColor('#05070D', '#0B1020', progress);
  const endColor = interpolateColor('#0B1020', '#1A2332', progress);
  gradient.addColorStop(0, startColor);
  gradient.addColorStop(1, endColor);
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  
  // Add teal glow circle (grows with progress)
  const glowSize = 100 + (progress * 300);
  const glowGradient = ctx.createRadialGradient(
    WIDTH / 2, HEIGHT / 2, 0,
    WIDTH / 2, HEIGHT / 2, glowSize
  );
  glowGradient.addColorStop(0, `rgba(45, 212, 191, ${0.5 * progress})`);
  glowGradient.addColorStop(1, 'rgba(45, 212, 191, 0)');
  ctx.fillStyle = glowGradient;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  
  // Add frame number text
  ctx.fillStyle = '#2DD4BF';
  ctx.font = 'bold 48px sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(`Frame ${i + 1} / ${frameCount}`, WIDTH / 2, HEIGHT / 2);
  
  // Add placeholder indicator
  ctx.font = '24px sans-serif';
  ctx.fillStyle = 'rgba(255, 255, 255, 0.5)';
  ctx.fillText('PLACEHOLDER - Awaiting Google Image Generation', WIDTH / 2, HEIGHT / 2 + 60);
  
  // Save as PNG
  const frameNumber = String(i + 1).padStart(4, '0');
  const filename = `frame-${frameNumber}.png`;
  const filepath = path.join(OUTPUT_DIR, filename);
  
  const buffer = canvas.toBuffer('image/png');
  fs.writeFileSync(filepath, buffer);
  
  if ((i + 1) % 10 === 0 || i === frameCount - 1) {
    console.log(`  Generated ${i + 1}/${frameCount} frames`);
  }
}

console.log(`✓ Complete! Frames saved to ${OUTPUT_DIR}`);

// Helper function to interpolate between two hex colors
function interpolateColor(color1, color2, factor) {
  const c1 = hexToRgb(color1);
  const c2 = hexToRgb(color2);
  
  const r = Math.round(c1.r + (c2.r - c1.r) * factor);
  const g = Math.round(c1.g + (c2.g - c1.g) * factor);
  const b = Math.round(c1.b + (c2.b - c1.b) * factor);
  
  return `rgb(${r}, ${g}, ${b})`;
}

function hexToRgb(hex) {
  const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
  return result ? {
    r: parseInt(result[1], 16),
    g: parseInt(result[2], 16),
    b: parseInt(result[3], 16)
  } : { r: 0, g: 0, b: 0 };
}
