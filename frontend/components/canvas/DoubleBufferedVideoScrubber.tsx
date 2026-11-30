'use client';

import React, { useEffect, useRef, useState, useCallback } from 'react';
import { SCENES, getCurrentScene, getTotalVh } from '@/content/scenes';
import { useStory } from '@/lib/store';

interface VideoState {
  sceneId: number;
  src: string;
  poster: string;
}

export default function DoubleBufferedVideoScrubber() {
  const { reducedMotion, progress, scene: activeSceneId } = useStory();
  const videoRefA = useRef<HTMLVideoElement>(null);
  const videoRefB = useRef<HTMLVideoElement>(null);
  
  // Track which buffer (A or B) is currently active and visible
  const [activeBuffer, setActiveBuffer] = useState<'A' | 'B'>('A');
  const [videoA, setVideoA] = useState<VideoState>({
    sceneId: 1,
    src: '/video/s01_1080.mp4',
    poster: '/posters/s01_poster.webp',
  });
  const [videoB, setVideoB] = useState<VideoState>({
    sceneId: 2,
    src: '/video/s02_1080.mp4',
    poster: '/posters/s02_poster.webp',
  });

  const [isMobile, setIsMobile] = useState(false);
  const targetProgressRef = useRef(0);
  const smoothedProgressRef = useRef(0);
  const activeSceneRef = useRef(SCENES[0]);
  const currentSceneIdRef = useRef(1);
  const animFrameRef = useRef<number | null>(null);

  // Detect mobile width for responsive _m clip selection
  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768);
    };
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  const getVideoSrc = useCallback((sceneId: number, mobile: boolean) => {
    const sStr = `s${String(sceneId).padStart(2, '0')}`;
    return mobile ? `/video/${sStr}_m.mp4` : `/video/${sStr}_1080.mp4`;
  }, []);

  const getPosterSrc = useCallback((sceneId: number) => {
    const sStr = `s${String(sceneId).padStart(2, '0')}`;
    return `/posters/${sStr}_poster.webp`;
  }, []);

  // Update scene buffer whenever active scene changes
  useEffect(() => {
    const currentScene = SCENES.find((s) => s.id === activeSceneId) || SCENES[0];
    activeSceneRef.current = currentScene;

    if (currentSceneIdRef.current !== currentScene.id) {
      const prevSceneId = currentSceneIdRef.current;
      currentSceneIdRef.current = currentScene.id;
      const isForward = currentScene.id >= prevSceneId;
      const nextSceneId = isForward 
        ? Math.min(20, currentScene.id + 1)
        : Math.max(1, currentScene.id - 1);

      if (activeBuffer === 'A') {
        // Prepare video B with current scene and crossfade
        setVideoB({
          sceneId: currentScene.id,
          src: getVideoSrc(currentScene.id, isMobile),
          poster: getPosterSrc(currentScene.id),
        });
        setActiveBuffer('B');
        // Preload next scene in buffer A
        setTimeout(() => {
          setVideoA({
            sceneId: nextSceneId,
            src: getVideoSrc(nextSceneId, isMobile),
            poster: getPosterSrc(nextSceneId),
          });
        }, 200);
      } else {
        // Prepare video A with current scene and crossfade
        setVideoA({
          sceneId: currentScene.id,
          src: getVideoSrc(currentScene.id, isMobile),
          poster: getPosterSrc(currentScene.id),
        });
        setActiveBuffer('A');
        // Preload next scene in buffer B
        setTimeout(() => {
          setVideoB({
            sceneId: nextSceneId,
            src: getVideoSrc(nextSceneId, isMobile),
            poster: getPosterSrc(nextSceneId),
          });
        }, 200);
      }
    }
  }, [activeSceneId, activeBuffer, isMobile, getVideoSrc, getPosterSrc]);

  // RequestAnimationFrame scrub loop with smoothed damped lerp
  useEffect(() => {
    if (reducedMotion) return;

    const scrubLoop = () => {
      const scrollPx = window.scrollY;
      const currentVh = (scrollPx / window.innerHeight) * 100;
      const scene = activeSceneRef.current;
      
      const sceneDurationVh = scene.endVh - scene.startVh;
      const rawProgress = (currentVh - scene.startVh) / Math.max(1, sceneDurationVh);
      const clampedProgress = Math.max(0, Math.min(1, rawProgress));
      targetProgressRef.current = clampedProgress;

      // Smooth damped lerp
      smoothedProgressRef.current += (targetProgressRef.current - smoothedProgressRef.current) * 0.15;

      const activeVideo = activeBuffer === 'A' ? videoRefA.current : videoRefB.current;
      if (activeVideo && activeVideo.duration) {
        if (!activeVideo.paused) {
          activeVideo.pause();
        }
        const targetTime = smoothedProgressRef.current * activeVideo.duration;
        if (Math.abs(activeVideo.currentTime - targetTime) > 0.02) {
          activeVideo.currentTime = targetTime;
        }
      }

      animFrameRef.current = requestAnimationFrame(scrubLoop);
    };

    animFrameRef.current = requestAnimationFrame(scrubLoop);
    return () => {
      if (animFrameRef.current) {
        cancelAnimationFrame(animFrameRef.current);
      }
    };
  }, [activeBuffer, reducedMotion]);

  // Reduced motion fallback: show static poster for active scene with gentle fade
  if (reducedMotion) {
    return (
      <div 
        aria-hidden="true" 
        className="fixed inset-0 pointer-events-none z-0 overflow-hidden bg-midnight-void"
      >
        <img
          src={getPosterSrc(activeSceneId)}
          alt=""
          className="w-full h-full object-cover transition-opacity duration-300 opacity-90"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-midnight-void/80 via-transparent to-midnight-void/60" />
      </div>
    );
  }

  return (
    <div 
      aria-hidden="true" 
      className="fixed inset-0 pointer-events-none z-0 overflow-hidden bg-midnight-void"
    >
      {/* Instant fallback poster layer underneath videos */}
      <img
        src={getPosterSrc(activeSceneId)}
        alt=""
        className="absolute inset-0 w-full h-full object-cover z-0"
      />

      {/* Video Buffer A */}
      <video
        ref={videoRefA}
        src={videoA.src}
        poster={videoA.poster}
        muted
        playsInline
        preload="auto"
        className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-150 ease-out ${
          activeBuffer === 'A' ? 'opacity-100 z-10' : 'opacity-0 z-0'
        }`}
      />

      {/* Video Buffer B */}
      <video
        ref={videoRefB}
        src={videoB.src}
        poster={videoB.poster}
        muted
        playsInline
        preload="auto"
        className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-150 ease-out ${
          activeBuffer === 'B' ? 'opacity-100 z-10' : 'opacity-0 z-0'
        }`}
      />

      {/* Subtle cinematic vignette scrim to enhance DOM text legibility (WCAG AA) */}
      <div className="absolute inset-0 z-20 bg-gradient-to-b from-[#05070D]/40 via-transparent to-[#05070D]/70 pointer-events-none" />
    </div>
  );
}
