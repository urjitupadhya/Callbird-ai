'use client';

import React, { useMemo } from 'react';
import { SCREEN_RECTANGLE } from '@/content/scenes';
import { useStory } from '@/lib/store';

/**
 * Scene 17: Dashboard Dive
 * Positions real screenshots (studio, dashboard, operator) over the glass monitor rectangle
 * Scales up around screen center in 3 stages across Scene 17's scroll range with cross-dissolve
 */
export default function Scene17DashboardDive({ 
  sceneProgress = 0,
  isActive = false 
}: { 
  sceneProgress: number;
  isActive: boolean;
}) {
  const { reducedMotion } = useStory();

  // 3 stages across sceneProgress [0, 1]
  // stage 0: 0.0 - 0.33 -> Studio screen
  // stage 1: 0.33 - 0.66 -> Live Call Center screen
  // stage 2: 0.66 - 1.0 -> Operator Desk screen
  const { stage, stageProgress, scale } = useMemo(() => {
    const clamped = Math.max(0, Math.min(1, sceneProgress));
    let s = 0;
    let sp = 0;
    if (clamped < 0.333) {
      s = 0;
      sp = clamped / 0.333;
    } else if (clamped < 0.666) {
      s = 1;
      sp = (clamped - 0.333) / 0.333;
    } else {
      s = 2;
      sp = (clamped - 0.666) / 0.334;
    }

    // Scale element up around center so it fills viewport from initial rectangle
    // Starting scale: 1.0 -> fills rectangle (~60% of frame)
    // Ending scale: ~1.65 -> fills full 100% viewport!
    const currentScale = 1.0 + (sp * 0.65);
    return { stage: s, stageProgress: sp, scale: currentScale };
  }, [sceneProgress]);

  if (!isActive) return null;

  const screens = [
    { name: 'Agent Studio', src: '/screens/studio.webp', label: 'Configure prompts, voices, policy rules' },
    { name: 'Governed Call Console', src: '/screens/console_stitch.webp', label: 'Real-time telemetry, deterministic AST router, active callers' },
    { name: 'Operator Desk', src: '/screens/operator.webp', label: 'Kill switch, human supervisor queue, SHA-256 ledger' },
  ];

  return (
    <div 
      aria-label="Scene 17 Dashboard Dive"
      className="fixed inset-0 pointer-events-none z-20 flex items-center justify-center overflow-hidden"
    >
      <div
        className="relative transition-transform duration-75 ease-out rounded-lg shadow-2xl overflow-hidden border border-primary-teal/40 bg-[#060b13]"
        style={{
          width: `${SCREEN_RECTANGLE.width}vw`,
          height: `${SCREEN_RECTANGLE.height}vh`,
          transformOrigin: `${SCREEN_RECTANGLE.centerX}% ${SCREEN_RECTANGLE.centerY}%`,
          transform: reducedMotion ? 'none' : `scale(${scale})`,
        }}
      >
        {screens.map((scr, idx) => (
          <div
            key={scr.name}
            className={`absolute inset-0 transition-opacity duration-300 ease-in-out ${
              stage === idx ? 'opacity-100 z-10' : 'opacity-0 z-0'
            }`}
          >
            <img
              src={scr.src}
              alt={scr.name}
              className="w-full h-full object-cover"
            />
            {/* Top glass reflection and badge */}
            <div className="absolute top-4 left-4 z-20 flex items-center gap-3 bg-midnight-bg/90 backdrop-blur-md px-3.5 py-1.5 rounded-full border border-primary-teal/30">
              <span className="w-2.5 h-2.5 rounded-full bg-primary-teal animate-pulse" />
              <span className="text-xs font-mono font-medium tracking-wide text-primary-teal">
                {scr.name}
              </span>
              <span className="text-[10px] text-muted-teal/70 hidden sm:inline">
                {scr.label}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
