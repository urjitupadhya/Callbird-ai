'use client';

import React from 'react';
import { useStory } from '@/lib/store';

interface SceneRevealProps {
  sceneId: number;
  startVh: number;
  endVh: number;
  children: React.ReactNode;
}

/**
 * Scene reveal container with smooth line mask rise & exit
 * WCAG AA accessible contrast on soft dark scrim card with backdrop blur
 */
export default function SceneReveal({ sceneId, startVh, endVh, children }: SceneRevealProps) {
  const { scene: activeSceneId, reducedMotion } = useStory();
  const isActive = activeSceneId === sceneId;

  return (
    <div
      aria-hidden={!isActive}
      className={`fixed inset-0 flex items-center justify-center z-10 transition-all duration-500 ease-out ${
        isActive 
          ? 'opacity-100 pointer-events-auto scale-100' 
          : 'opacity-0 pointer-events-none scale-95'
      }`}
      style={{
        transform: reducedMotion 
          ? 'none' 
          : isActive 
            ? 'translateY(0px)' 
            : 'translateY(24px)',
        transitionProperty: 'opacity, transform',
      }}
    >
      <div className="w-full max-w-5xl px-6 md:px-12 flex flex-col items-center justify-center">
        <div className="scrim-card w-full max-w-4xl p-8 md:p-12 rounded-2xl bg-[#05070D]/75 backdrop-blur-xl border border-primary-teal/20 shadow-2xl">
          {children}
        </div>
      </div>
    </div>
  );
}
