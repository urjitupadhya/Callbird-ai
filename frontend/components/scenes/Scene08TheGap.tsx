'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 08: The Gap
 * 
 * Visual: HTML/CSS - Visual gap between understanding and authority
 * Message: "But understanding isn't enough"
 * Duration: 200vh
 * 
 * Shows the critical gap: AI can understand, but who gives it
 * authority to act on customer accounts?
 */
export default function Scene08TheGap() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const leftRef = useRef<HTMLDivElement>(null);
  const rightRef = useRef<HTMLDivElement>(null);
  const gapRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !leftRef.current || !rightRef.current || !gapRef.current || !headingRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene08}`,
          scrub: 0.6,
        },
      });

      // Fade in both sides (0% → 20%)
      tl.fromTo(
        [leftRef.current, rightRef.current],
        { opacity: 0, y: 30 },
        { opacity: 1, y: 0, duration: 0.2, ease: 'power2.out' }
      );

      // Widen the gap (20% → 50%)
      tl.fromTo(
        gapRef.current,
        { width: '50px' },
        { width: '150px', duration: 0.3, ease: 'power2.out' }
      );

      // Fade in heading (50% → 70%)
      tl.fromTo(
        headingRef.current,
        { opacity: 0, y: 20 },
        { opacity: 1, y: 0, duration: 0.2, ease: 'power2.out' }
      );

      // Hold (70% → 100%)
      tl.to({}, { duration: 0.3 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <section
      id="scene-08"
      ref={sceneRef}
      className="relative flex flex-col items-center justify-center"
      style={{
        height: SCENE_HEIGHTS.scene08,
        backgroundColor: '#05070D',
      }}
    >
      <div className="relative z-10 flex items-center justify-center gap-0 mb-12">
        <div
          ref={leftRef}
          className="text-center p-8 rounded-lg"
          style={{
            backgroundColor: 'rgba(45, 212, 191, 0.1)',
            borderRight: '2px solid rgba(45, 212, 191, 0.3)',
          }}
        >
          <div className="text-3xl mb-3">🧠</div>
          <div className="text-lg font-bold text-callbird-teal mb-2">
            Understanding
          </div>
          <div className="text-sm text-text-muted">
            Knows what the customer needs
          </div>
        </div>

        <div
          ref={gapRef}
          className="relative"
          style={{
            width: '50px',
            height: '2px',
            backgroundColor: '#FF4444',
          }}
        >
          <div
            className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 text-xs uppercase tracking-wider whitespace-nowrap"
            style={{ color: '#FF4444' }}
          >
            THE GAP
          </div>
        </div>

        <div
          ref={rightRef}
          className="text-center p-8 rounded-lg"
          style={{
            backgroundColor: 'rgba(45, 212, 191, 0.1)',
            borderLeft: '2px solid rgba(45, 212, 191, 0.3)',
          }}
        >
          <div className="text-3xl mb-3">⚡</div>
          <div className="text-lg font-bold text-callbird-teal mb-2">
            Authority
          </div>
          <div className="text-sm text-text-muted">
            Permission to act on accounts
          </div>
        </div>
      </div>

      <h2
        ref={headingRef}
        className="text-4xl md:text-5xl lg:text-6xl font-light tracking-tight text-center px-4"
        style={{
          color: '#FFFFFF',
          textShadow: '0 4px 20px rgba(0, 0, 0, 0.5)',
        }}
      >
        But understanding isn't enough
      </h2>
    </section>
  );
}
