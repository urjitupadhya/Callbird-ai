'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 19: The Innovation
 * Duration: 350vh
 */
export default function Scene19TheInnovation() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const cardsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !cardsRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene19}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.2 });

      const cards = cardsRef.current ? Array.from(cardsRef.current.querySelectorAll('.innovation-card')) : [];
      cards.forEach((card, i) => {
        tl.fromTo(card, { opacity: 0, y: 30, scale: 0.95 }, { opacity: 1, y: 0, scale: 1, duration: 0.15 }, `+=${i * 0.1}`);
      });

      tl.to({}, { duration: 0.45 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const innovations = [
    { icon: '🔒', title: 'Policy as Code', desc: 'Boundaries the AI cannot cross' },
    { icon: '👤', title: 'Human-in-the-Loop', desc: 'Approval gates for high-stakes decisions' },
    { icon: '📜', title: 'Immutable Audit', desc: 'Every action logged forever' },
  ];

  return (
    <section
      id="scene-19"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{ height: SCENE_HEIGHTS.scene19, backgroundColor: '#05070D' }}
    >
      <div className="relative z-10 text-center px-4 max-w-5xl">
        <h2
          ref={headingRef}
          className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-16"
          style={{ color: '#FFFFFF' }}
        >
          The innovation that matters
        </h2>

        <div ref={cardsRef} className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {innovations.map((item, i) => (
            <div
              key={i}
              className="innovation-card p-8 rounded-lg"
              style={{
                backgroundColor: 'rgba(45, 212, 191, 0.05)',
                border: '2px solid rgba(45, 212, 191, 0.2)',
              }}
            >
              <div className="text-6xl mb-6">{item.icon}</div>
              <div className="text-2xl font-light mb-4 text-callbird-teal">{item.title}</div>
              <div className="text-base" style={{ color: 'rgba(255, 255, 255, 0.7)' }}>
                {item.desc}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
