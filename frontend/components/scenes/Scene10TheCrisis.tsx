'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 10: The Crisis
 * 
 * Visual: HTML/CSS - Dramatic question hanging in space
 * Message: "But who decides?"
 * Duration: 220vh
 * 
 * The pivot question: if AI shouldn't be trusted with full autonomy,
 * how do we handle high-stakes decisions at scale?
 */
export default function Scene10TheCrisis() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const questionRef = useRef<HTMLHeadingElement>(null);
  const contextRef = useRef<HTMLDivElement>(null);
  const examplesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !questionRef.current || !contextRef.current || !examplesRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene10}`,
          scrub: 0.6,
        },
      });

      // Fade in question (0% → 30%)
      tl.fromTo(
        questionRef.current,
        { opacity: 0, scale: 0.8, rotateX: -20 },
        { opacity: 1, scale: 1, rotateX: 0, duration: 0.3, ease: 'power2.out' }
      );

      // Fade in context (30% → 50%)
      tl.fromTo(
        contextRef.current,
        { opacity: 0, y: 30 },
        { opacity: 1, y: 0, duration: 0.2, ease: 'power2.out' }
      );

      // Fade in examples (50% → 80%)
      const exampleItems = examplesRef.current ? Array.from(examplesRef.current.querySelectorAll('.example-item')) : [];
      exampleItems.forEach((item, index) => {
        tl.fromTo(
          item,
          { opacity: 0, y: 20 },
          { opacity: 1, y: 0, duration: 0.1, ease: 'power2.out' },
          `+=${index * 0.05}`
        );
      });

      // Hold (80% → 100%)
      tl.to({}, { duration: 0.2 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const examples = [
    { icon: '💰', text: 'Process $500 refund' },
    { icon: '🗓️', text: 'Reschedule surgery appointment' },
    { icon: '🔐', text: 'Reset account password' },
  ];

  return (
    <section
      id="scene-10"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{
        height: SCENE_HEIGHTS.scene10,
        backgroundColor: '#05070D',
      }}
    >
      <div className="relative z-10 text-center px-4 max-w-4xl">
        <h2
          ref={questionRef}
          className="text-6xl md:text-7xl lg:text-8xl font-light tracking-tight mb-8"
          style={{
            color: '#FFFFFF',
            textShadow: '0 8px 40px rgba(255, 255, 255, 0.3)',
            transform: 'perspective(1000px)',
          }}
        >
          But who decides?
        </h2>

        <p
          ref={contextRef}
          className="text-xl md:text-2xl font-light tracking-wide mb-12"
          style={{
            color: 'rgba(255, 255, 255, 0.6)',
            textShadow: '0 2px 10px rgba(0, 0, 0, 0.5)',
          }}
        >
          When the stakes are high, autonomy isn't enough
        </p>

        <div
          ref={examplesRef}
          className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-3xl mx-auto"
        >
          {examples.map((example, index) => (
            <div
              key={index}
              className="example-item p-6 rounded-lg"
              style={{
                backgroundColor: 'rgba(255, 68, 68, 0.05)',
                border: '2px solid rgba(255, 68, 68, 0.2)',
              }}
            >
              <div className="text-4xl mb-3">{example.icon}</div>
              <div
                className="text-base font-light"
                style={{ color: 'rgba(255, 255, 255, 0.8)' }}
              >
                {example.text}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
