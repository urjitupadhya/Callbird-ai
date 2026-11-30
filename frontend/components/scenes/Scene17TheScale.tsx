'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 17: The Scale
 * Duration: 450vh (pinned)
 */
export default function Scene17TheScale() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const scaleRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !scaleRef.current) return;

    const ctx = gsap.context(() => {
      ScrollTrigger.create({
        trigger: sceneRef.current,
        start: 'top top',
        end: `+=${SCENE_HEIGHTS.scene17}`,
        pin: true,
        anticipatePin: 1,
      });

      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene17}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.15 });
      tl.fromTo(scaleRef.current, { opacity: 0, scale: 0.5 }, { opacity: 1, scale: 1, duration: 0.3 });
      tl.to({}, { duration: 0.55 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const metrics = [
    { val: '10k+', label: 'Calls per day' },
    { val: '24/7', label: 'Always available' },
    { val: '12', label: 'Languages supported' },
    { val: '<1s', label: 'Response time' },
  ];

  return (
    <section
      id="scene-17"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{ height: SCENE_HEIGHTS.scene17, backgroundColor: '#05070D' }}
    >
      <div className="relative z-10 text-center px-4 max-w-5xl">
        <h2
          ref={headingRef}
          className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-16"
          style={{ color: '#FFFFFF' }}
        >
          Scale without sacrifice
        </h2>

        <div ref={scaleRef} className="grid grid-cols-2 md:grid-cols-4 gap-8">
          {metrics.map((m, i) => (
            <div key={i}>
              <div className="text-4xl md:text-5xl font-bold text-callbird-teal mb-2">{m.val}</div>
              <div className="text-sm uppercase tracking-wider text-text-muted">{m.label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
