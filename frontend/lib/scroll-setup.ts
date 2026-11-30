import Lenis from '@studio-freight/lenis';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

// Register GSAP plugins
if (typeof window !== 'undefined') {
  gsap.registerPlugin(ScrollTrigger);
}

export function initLenisScroll() {
  // Initialize Lenis smooth scroll
  const lenis = new Lenis({
    duration: 1.2,
    easing: (t: number) => Math.min(1, 1.001 - Math.pow(2, -10 * t)), // easeOutExpo
  });

  // Connect Lenis to GSAP ScrollTrigger
  lenis.on('scroll', ScrollTrigger.update);

  // Update Lenis on every GSAP tick
  gsap.ticker.add((time) => {
    lenis.raf(time * 1000);
  });

  // Disable lag smoothing for scroll-driven animations
  gsap.ticker.lagSmoothing(0);

  // Expose lenis globally for debugging
  if (typeof window !== 'undefined') {
    (window as any).lenis = lenis;
  }

  return lenis;
}

// Helper to create scroll-scrubbed timeline
export function createScrollTimeline(trigger: string, options?: ScrollTrigger.Vars) {
  return gsap.timeline({
    scrollTrigger: {
      trigger,
      start: 'top top',
      end: 'bottom top',
      scrub: 0.6,
      ...options,
    },
  });
}

// Helper for pinned scenes
export function createPinnedScene(
  trigger: string,
  duration: string = '200vh',
  options?: Partial<ScrollTrigger.Vars>
) {
  return {
    trigger,
    start: 'top top',
    end: `+=${duration}`,
    pin: true,
    scrub: 0.6,
    anticipatePin: 1,
    ...options,
  };
}
