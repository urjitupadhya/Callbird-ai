'use client';

import { useState, useEffect, useRef } from 'react';

interface VideoBackgroundProps {
  sceneId: number;
}

export default function VideoBackground({ sceneId }: VideoBackgroundProps) {
  const [isMobile, setIsMobile] = useState(false);
  const [isVideoLoaded, setIsVideoLoaded] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);

  const sStr = `s${String(sceneId).padStart(2, '0')}`;
  const videoSrc = isMobile ? `/video/${sStr}_m.mp4` : `/video/${sStr}_1080.mp4`;
  const posterSrc = `/posters/${sStr}_poster.webp`;

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768);
    };
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.load();
      videoRef.current.play().catch(() => {
        // Autoplay policy fallback
      });
    }
  }, [videoSrc]);

  return (
    <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
      {/* 0ms High-Res Poster Frame Fallback */}
      <img
        src={posterSrc}
        alt=""
        className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-1000 ${
          isVideoLoaded ? 'opacity-0' : 'opacity-100'
        }`}
      />

      {/* Seamless Autoplay Loop Video */}
      <video
        ref={videoRef}
        src={videoSrc}
        poster={posterSrc}
        autoPlay
        loop
        muted
        playsInline
        preload="auto"
        onLoadedData={() => setIsVideoLoaded(true)}
        className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-1000 ${
          isVideoLoaded ? 'opacity-85' : 'opacity-0'
        }`}
      />

      {/* Soft Cinematic Scrim Gradient (WCAG AA Readability) */}
      <div className="absolute inset-0 bg-gradient-to-b from-[#05070D]/60 via-transparent to-[#05070D]/85" />

      {/* Ambient Particle Glow */}
      <div 
        className="absolute inset-0 opacity-30 mix-blend-screen pointer-events-none"
        style={{
          background: `radial-gradient(circle at 50% 50%, rgba(45, 212, 191, 0.25) 0%, transparent 60%)`,
        }}
      />
    </div>
  );
}
