'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 06: The Error
 * 
 * Visual: HTML/CSS - Error messages and broken promises
 * Message: "Traditional AI agents fail"
 * Duration: 400vh (pinned)
 * 
 * Shows the failure modes of traditional AI agents: hallucinations,
 * prompt injection, policy violations. Pure HTML/CSS animation.
 */
export default function Scene06TheError() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const errorListRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !errorListRef.current) return;

    const ctx = gsap.context(() => {
      // Pin the scene
      ScrollTrigger.create({
        trigger: sceneRef.current,
        start: 'top top',
        end: `+=${SCENE_HEIGHTS.scene06}`,
        pin: true,
        anticipatePin: 1,
      });

      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene06}`,
          scrub: 0.6,
        },
      });

      const errorListEl = errorListRef.current;
      if (!errorListEl) return;
      const errorItems = errorListEl.querySelectorAll('.error-item');

      // Fade in heading (0% → 15%)
      tl.fromTo(
        headingRef.current,
        { opacity: 0, y: 40 },
        { opacity: 1, y: 0, duration: 0.15, ease: 'power2.out' }
      );

      // Stagger in error items (15% → 75%)
      errorItems.forEach((item, index) => {
        tl.fromTo(
          item,
          { opacity: 0, x: -50, rotateX: -15 },
          { opacity: 1, x: 0, rotateX: 0, duration: 0.15, ease: 'power2.out' },
          `+=${index * 0.1}`
        );
      });

      // Hold (75% → 85%)
      tl.to({}, { duration: 0.1 });

      // Glitch effect (85% → 100%)
      tl.to(errorListEl, {
        filter: 'hue-rotate(180deg) saturate(2)',
        duration: 0.05,
        yoyo: true,
        repeat: 3,
      });

      tl.to(errorListEl, {
        opacity: 0.5,
        duration: 0.1,
      });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const errors = [
    { label: 'HALLUCINATION', desc: "Made up a refund policy that doesn't exist" },
    { label: 'PROMPT INJECTION', desc: 'User tricked it into revealing system instructions' },
    { label: 'POLICY VIOLATION', desc: 'Granted a refund outside the 30-day window' },
    { label: 'DUPLICATE ACTION', desc: 'Rescheduled the same appointment twice' },
    { label: 'STALE STATE', desc: 'Operated on outdated customer data' },
  ];

  return (
    <section
      id="scene-06"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{
        height: SCENE_HEIGHTS.scene06,
        backgroundColor: '#05070D',
      }}
    >
      <div className="relative z-10 text-center px-4 max-w-4xl">
        <h2
          ref={headingRef}
          className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-16"
          style={{
            color: '#FF4444',
            textShadow: '0 4px 20px rgba(255, 68, 68, 0.5)',
          }}
        >
          Traditional AI agents fail
        </h2>

        <div ref={errorListRef} className="space-y-6">
          {errors.map((error, index) => (
            <div
              key={index}
              className="error-item p-6 rounded-lg border-2 text-left"
              style={{
                borderColor: '#FF4444',
                backgroundColor: 'rgba(255, 68, 68, 0.05)',
                backdropFilter: 'blur(10px)',
              }}
            >
              <div
                className="text-lg font-bold mb-2 tracking-wider"
                style={{ color: '#FF4444' }}
              >
                ⚠️ {error.label}
              </div>
              <div
                className="text-base"
                style={{ color: 'rgba(255, 255, 255, 0.7)' }}
              >
                {error.desc}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
