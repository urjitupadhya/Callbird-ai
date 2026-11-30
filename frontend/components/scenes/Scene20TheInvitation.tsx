'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 20: The Invitation
 * Duration: 150vh
 * The final call to action
 */
export default function Scene20TheInvitation() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const ctaRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !ctaRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene20}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.3 });
      tl.fromTo(ctaRef.current, { opacity: 0, y: 30, scale: 0.95 }, { opacity: 1, y: 0, scale: 1, duration: 0.3 });
      tl.to({}, { duration: 0.4 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <section
      id="scene-20"
      ref={sceneRef}
      className="relative flex flex-col items-center justify-center"
      style={{ height: SCENE_HEIGHTS.scene20, backgroundColor: '#05070D' }}
    >
      <div className="relative z-10 text-center px-4 max-w-4xl">
        <h2
          ref={headingRef}
          className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-12"
          style={{ color: '#FFFFFF', textShadow: '0 4px 20px rgba(0, 0, 0, 0.5)' }}
        >
          Ready to govern <br />
          <span style={{ color: '#2DD4BF' }}>every conversation?</span>
        </h2>

        <div ref={ctaRef} className="space-y-6">
          <button
            className="px-12 py-4 rounded-full text-lg font-light tracking-wide transition-all hover:scale-105"
            style={{
              backgroundColor: '#2DD4BF',
              color: '#05070D',
              boxShadow: '0 8px 30px rgba(45, 212, 191, 0.4)',
            }}
          >
            Request a Demo
          </button>

          <p className="text-sm uppercase tracking-widest" style={{ color: 'rgba(255, 255, 255, 0.5)' }}>
            Join the future of governed AI
          </p>
        </div>
      </div>

      <footer className="absolute bottom-8 text-center w-full px-4">
        <p className="text-xs uppercase tracking-widest" style={{ color: 'rgba(255, 255, 255, 0.3)' }}>
          Callbird AI © 2026 · Policy is never in the prompt
        </p>
      </footer>
    </section>
  );
}
