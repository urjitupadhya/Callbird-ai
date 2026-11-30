'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 14: The Proof
 * Duration: 320vh
 */
export default function Scene14TheProof() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const statsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !statsRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene14}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.2 });
      tl.fromTo(statsRef.current, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.3 });
      tl.to({}, { duration: 0.5 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <section
      id="scene-14"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{ height: SCENE_HEIGHTS.scene14, backgroundColor: '#05070D' }}
    >
      <div className="relative z-10 text-center px-4 max-w-5xl">
        <h2
          ref={headingRef}
          className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-16"
          style={{ color: '#FFFFFF' }}
        >
          The proof is in production
        </h2>

        <div ref={statsRef} className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {[
            { val: '99.7%', label: 'Policy Compliance' },
            { val: '0', label: 'Hallucinations' },
            { val: '< 200ms', label: 'Avg Decision Time' },
            { val: '100%', label: 'Auditability' },
          ].map((stat, i) => (
            <div key={i}>
              <div className="text-5xl font-bold text-callbird-teal mb-2">{stat.val}</div>
              <div className="text-sm uppercase tracking-wider text-text-muted">{stat.label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
