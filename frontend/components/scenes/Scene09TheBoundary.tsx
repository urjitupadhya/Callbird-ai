'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import CanvasFrameSequence from '../canvas/CanvasFrameSequence';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 09: The Boundary
 * 
 * Visual: Force field barrier with hexagonal cells - the policy wall
 * Message: "Policy is never in the prompt"
 * Duration: 180vh
 * 
 * Introduces the core innovation: policy enforcement as code,
 * not as instructions the LLM might ignore.
 */
export default function Scene09TheBoundary() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const taglineRef = useRef<HTMLParagraphElement>(null);
  const checklistRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !taglineRef.current || !checklistRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene09}`,
          scrub: 0.6,
        },
      });

      // Fade in tagline (0% → 20%)
      tl.fromTo(
        taglineRef.current,
        { opacity: 0, y: -20 },
        { opacity: 1, y: 0, duration: 0.2, ease: 'power2.out' }
      );

      // Fade in heading (20% → 40%)
      tl.fromTo(
        headingRef.current,
        { opacity: 0, scale: 0.95 },
        { opacity: 1, scale: 1, duration: 0.2, ease: 'power2.out' }
      );

      // Fade in checklist items (40% → 80%)
      const items = checklistRef.current ? Array.from(checklistRef.current.querySelectorAll('.check-item')) : [];
      items.forEach((item, index) => {
        tl.fromTo(
          item,
          { opacity: 0, x: -30 },
          { opacity: 1, x: 0, duration: 0.1, ease: 'power2.out' },
          `+=${index * 0.05}`
        );
      });

      // Hold (80% → 100%)
      tl.to({}, { duration: 0.2 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const checks = [
    'Refund within 30 days?',
    'Appointment not yet occurred?',
    'Customer identity verified?',
    'Action not already executed?',
  ];

  return (
    <>
      {/* Cinematic frame sequence */}
      <CanvasFrameSequence
        clipPath="/cinematic/clip-04-boundary/"
        frameCount={45}
        scrollTrigger="#scene-09"
        scrollStart="top top"
        scrollEnd={`+=${SCENE_HEIGHTS.scene09}`}
        zIndex={0}
      />

      {/* Text overlay */}
      <section
        id="scene-09"
        ref={sceneRef}
        className="relative flex items-center justify-center"
        style={{
          height: SCENE_HEIGHTS.scene09,
          backgroundColor: 'transparent',
        }}
      >
        <div className="relative z-10 text-center px-4 max-w-3xl">
          <p
            ref={taglineRef}
            className="text-sm md:text-base uppercase tracking-widest mb-6"
            style={{
              color: '#2DD4BF',
              textShadow: '0 2px 10px rgba(45, 212, 191, 0.5)',
            }}
          >
            The Core Innovation
          </p>

          <h2
            ref={headingRef}
            className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-12"
            style={{
              color: '#FFFFFF',
              textShadow: '0 4px 20px rgba(0, 0, 0, 0.5)',
            }}
          >
            Policy is never<br />in the prompt
          </h2>

          <div
            ref={checklistRef}
            className="space-y-4 text-left max-w-md mx-auto"
          >
            {checks.map((check, index) => (
              <div
                key={index}
                className="check-item flex items-center gap-4 p-4 rounded-lg"
                style={{
                  backgroundColor: 'rgba(45, 212, 191, 0.05)',
                  border: '1px solid rgba(45, 212, 191, 0.2)',
                }}
              >
                <div
                  className="text-2xl"
                  style={{ color: '#2DD4BF' }}
                >
                  ✓
                </div>
                <div
                  className="text-base md:text-lg"
                  style={{ color: 'rgba(255, 255, 255, 0.9)' }}
                >
                  {check}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
