'use client';

import { useStory } from '@/lib/store';
import { SCENES } from '@/content/scenes';

/**
 * Progress rail: visual indicator of scroll position
 * Keyboard navigable (PageUp/PageDown, Home/End)
 */
export default function ProgressRail() {
  const { scene } = useStory();

  const handleDotClick = (targetScene: number) => {
    const targetVh = SCENES.find(s => s.id === targetScene)?.startVh || 0;
    const targetPx = (targetVh / 100) * window.innerHeight;
    
    window.scrollTo({
      top: targetPx,
      behavior: 'smooth',
    });
  };

  return (
    <nav className="progress-rail" aria-label="Story progress">
      {SCENES.map((s) => (
        <button
          key={s.id}
          className={`progress-dot ${scene === s.id ? 'active' : ''}`}
          onClick={() => handleDotClick(s.id)}
          aria-label={`Go to scene ${s.id}: ${s.name}`}
          aria-current={scene === s.id ? 'true' : undefined}
        />
      ))}
    </nav>
  );
}
