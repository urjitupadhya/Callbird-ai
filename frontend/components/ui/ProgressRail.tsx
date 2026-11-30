'use client';

import { useEffect, useState } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

const SCENE_COUNT = 20;

export default function ProgressRail() {
  const [currentScene, setCurrentScene] = useState(1);

  useEffect(() => {
    // Update current scene based on scroll position
    const updateCurrentScene = () => {
      const scrollProgress = window.scrollY / (document.documentElement.scrollHeight - window.innerHeight);
      const scene = Math.min(Math.floor(scrollProgress * SCENE_COUNT) + 1, SCENE_COUNT);
      setCurrentScene(scene);
    };

    window.addEventListener('scroll', updateCurrentScene);
    return () => window.removeEventListener('scroll', updateCurrentScene);
  }, []);

  const scrollToScene = (sceneIndex: number) => {
    const totalHeight = document.documentElement.scrollHeight - window.innerHeight;
    const targetScroll = (totalHeight / SCENE_COUNT) * (sceneIndex - 1);
    window.scrollTo({ top: targetScroll, behavior: 'smooth' });
  };

  return (
    <div className="fixed right-6 top-1/2 -translate-y-1/2 z-50 flex flex-col gap-2">
      {Array.from({ length: SCENE_COUNT }).map((_, i) => {
        const sceneNum = i + 1;
        const isActive = sceneNum === currentScene;
        
        return (
          <button
            key={sceneNum}
            onClick={() => scrollToScene(sceneNum)}
            className={`
              w-2 h-2 rounded-full transition-all duration-300
              ${isActive 
                ? 'bg-callbird-teal scale-150 shadow-[0_0_12px_rgba(45,212,191,0.6)]' 
                : 'bg-text-muted/30 hover:bg-text-muted/60'
              }
            `}
            aria-label={`Go to scene ${sceneNum}`}
          />
        );
      })}
    </div>
  );
}
