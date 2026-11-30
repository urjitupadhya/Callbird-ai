'use client';

import { useState, useEffect } from 'react';
import { useStory } from '@/lib/store';

interface PreloaderProps {
  onComplete?: (soundChoice: boolean) => void;
}

/**
 * Preloader with sound choice & auto-dismiss fallback
 * Fades out smoothly so content is never blocked
 */
export default function Preloader({ onComplete }: PreloaderProps) {
  const [isVisible, setIsVisible] = useState(true);
  const [isFading, setIsFading] = useState(false);
  const { setSoundOn, setReducedMotion } = useStory();

  const dismiss = (withSound: boolean) => {
    setSoundOn(withSound);
    if (typeof window !== 'undefined') {
      const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      setReducedMotion(prefersReducedMotion);
    }
    setIsFading(true);
    setTimeout(() => {
      setIsVisible(false);
      onComplete?.(withSound);
    }, 600);
  };

  // Auto-dismiss after 2.5 seconds if user doesn't click, ensuring instant viewability
  useEffect(() => {
    const timer = setTimeout(() => {
      if (isVisible && !isFading) {
        dismiss(false);
      }
    }, 2500);
    return () => clearTimeout(timer);
  }, [isVisible, isFading]);

  if (!isVisible) {
    return null;
  }

  return (
    <div 
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center bg-[#05070D] transition-opacity duration-700 ease-out ${
        isFading ? 'opacity-0 pointer-events-none' : 'opacity-100'
      }`}
    >
      <div className="text-center space-y-6 max-w-md px-6">
        <div className="w-12 h-12 rounded-full border-2 border-primary-teal/30 border-t-primary-teal animate-spin mx-auto" />
        
        <h1 className="display-text text-4xl text-primary-teal text-glow">
          Callbird AI
        </h1>
        
        <p className="text-base text-muted-teal/90">
          Governed AI Voice Agents · Cryptographic Ledger
        </p>
        
        <div className="flex gap-4 justify-center pt-2">
          <button
            onClick={() => dismiss(true)}
            className="px-6 py-2.5 rounded-full text-sm font-semibold bg-primary-teal text-midnight-void hover:scale-105 transition-transform shadow-lg shadow-primary-teal/20"
          >
            Enter with sound
          </button>
          <button
            onClick={() => dismiss(false)}
            className="px-6 py-2.5 rounded-full text-sm font-semibold border border-primary-teal/40 text-primary-teal hover:bg-primary-teal/10 transition-colors"
          >
            Enter without sound
          </button>
        </div>
        
        <p className="text-[11px] text-muted-teal/50 pt-4">
          Scroll down to scrub the film
        </p>
      </div>
    </div>
  );
}
