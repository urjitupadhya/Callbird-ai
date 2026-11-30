'use client';

import { useEffect, useRef, useState } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

interface CanvasFrameSequenceProps {
  /** Folder path containing frame images (e.g., '/cinematic/clip-01-signal/') */
  clipPath: string;
  /** Total number of frames in the sequence */
  frameCount: number;
  /** CSS selector for scroll trigger element */
  scrollTrigger: string;
  /** Optional: custom scroll start position (default: 'top top') */
  scrollStart?: string;
  /** Optional: custom scroll end position (default: 'bottom top') */
  scrollEnd?: string;
  /** Optional: CSS class for container */
  className?: string;
  /** Optional: z-index for layering */
  zIndex?: number;
}

/**
 * CanvasFrameSequence
 * 
 * Renders a scroll-driven frame sequence animation on a canvas element.
 * As the user scrolls, the component draws different frames from a pre-generated
 * image sequence, creating cinematic motion tied to scroll position.
 * 
 * Usage:
 * ```tsx
 * <CanvasFrameSequence
 *   clipPath="/cinematic/clip-01-signal/"
 *   frameCount={30}
 *   scrollTrigger="#scene-04"
 *   scrollStart="top top"
 *   scrollEnd="bottom top"
 * />
 * ```
 */
export default function CanvasFrameSequence({
  clipPath,
  frameCount,
  scrollTrigger,
  scrollStart = 'top top',
  scrollEnd = 'bottom top',
  className = '',
  zIndex = 0,
}: CanvasFrameSequenceProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const contextRef = useRef<CanvasRenderingContext2D | null>(null);
  const framesRef = useRef<HTMLImageElement[]>([]);
  const [isLoaded, setIsLoaded] = useState(false);
  const [loadProgress, setLoadProgress] = useState(0);
  const currentFrameRef = useRef(0);

  // Preload all frames
  useEffect(() => {
    const frames: HTMLImageElement[] = [];
    let loadedCount = 0;

    const handleImageLoad = () => {
      loadedCount++;
      setLoadProgress(Math.round((loadedCount / frameCount) * 100));
      
      if (loadedCount === frameCount) {
        framesRef.current = frames;
        setIsLoaded(true);
        
        // Draw first frame once loaded
        if (canvasRef.current && contextRef.current && frames[0]) {
          drawFrame(0);
        }
      }
    };

    // Load all frame images
    for (let i = 0; i < frameCount; i++) {
      const img = new Image();
      const frameNumber = String(i + 1).padStart(4, '0');
      img.src = `${clipPath}frame-${frameNumber}.png`;
      img.onload = handleImageLoad;
      img.onerror = () => {
        console.error(`Failed to load frame: ${img.src}`);
        handleImageLoad(); // Count as loaded even on error to progress
      };
      frames.push(img);
    }

    return () => {
      // Cleanup
      frames.forEach(img => {
        img.onload = null;
        img.onerror = null;
      });
    };
  }, [clipPath, frameCount]);

  // Initialize canvas context
  useEffect(() => {
    if (!canvasRef.current) return;
    
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d', { alpha: true });
    
    if (!ctx) {
      console.error('Failed to get canvas 2D context');
      return;
    }
    
    contextRef.current = ctx;
    
    // Set canvas size to match viewport
    const resizeCanvas = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      
      // Redraw current frame after resize
      if (isLoaded && framesRef.current[currentFrameRef.current]) {
        drawFrame(currentFrameRef.current);
      }
    };
    
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);
    
    return () => {
      window.removeEventListener('resize', resizeCanvas);
    };
  }, [isLoaded]);

  // Draw a specific frame to canvas
  const drawFrame = (frameIndex: number) => {
    const canvas = canvasRef.current;
    const ctx = contextRef.current;
    const frames = framesRef.current;
    
    if (!canvas || !ctx || !frames.length) return;
    
    const frame = frames[Math.floor(frameIndex)];
    if (!frame || !frame.complete) return;
    
    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Calculate scaling to cover viewport while maintaining aspect ratio
    const canvasAspect = canvas.width / canvas.height;
    const frameAspect = frame.width / frame.height;
    
    let drawWidth = canvas.width;
    let drawHeight = canvas.height;
    let offsetX = 0;
    let offsetY = 0;
    
    if (canvasAspect > frameAspect) {
      // Canvas is wider - scale to width
      drawHeight = canvas.width / frameAspect;
      offsetY = (canvas.height - drawHeight) / 2;
    } else {
      // Canvas is taller - scale to height
      drawWidth = canvas.height * frameAspect;
      offsetX = (canvas.width - drawWidth) / 2;
    }
    
    // Draw frame centered and scaled
    ctx.drawImage(frame, offsetX, offsetY, drawWidth, drawHeight);
    
    currentFrameRef.current = frameIndex;
  };

  // Setup scroll-driven animation
  useEffect(() => {
    if (!isLoaded || !canvasRef.current) return;
    
    // Check for reduced motion preference
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    
    if (prefersReducedMotion) {
      // Just show middle frame for reduced motion
      drawFrame(Math.floor(frameCount / 2));
      return;
    }
    
    // Create animation object for GSAP to control
    const animation = { frame: 0 };
    
    // Create scroll-driven animation
    const tween = gsap.to(animation, {
      frame: frameCount - 1,
      ease: 'none',
      scrollTrigger: {
        trigger: scrollTrigger,
        start: scrollStart,
        end: scrollEnd,
        scrub: 0.5, // Smooth scrubbing
        onUpdate: (self) => {
          // Update frame based on scroll progress
          const frameIndex = Math.floor(self.progress * (frameCount - 1));
          drawFrame(frameIndex);
        },
      },
    });
    
    return () => {
      tween.scrollTrigger?.kill();
      tween.kill();
    };
  }, [isLoaded, frameCount, scrollTrigger, scrollStart, scrollEnd]);

  return (
    <div 
      className={`canvas-frame-sequence ${className}`}
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        width: '100vw',
        height: '100vh',
        zIndex,
        pointerEvents: 'none',
      }}
    >
      <canvas
        ref={canvasRef}
        style={{
          width: '100%',
          height: '100%',
          display: 'block',
        }}
      />
      
      {/* Loading indicator */}
      {!isLoaded && (
        <div
          style={{
            position: 'absolute',
            top: '50%',
            left: '50%',
            transform: 'translate(-50%, -50%)',
            color: '#2DD4BF',
            fontSize: '14px',
            fontFamily: 'monospace',
            pointerEvents: 'auto',
          }}
        >
          Loading frames... {loadProgress}%
        </div>
      )}
    </div>
  );
}
