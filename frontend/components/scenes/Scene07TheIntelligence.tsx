'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import CanvasFrameSequence from '../canvas/CanvasFrameSequence';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 07: The Intelligence
 * 
 * Visual: AI neural network processing, data flowing into sphere
 * Message: "Enter: The Intelligence Layer"
 * Duration: 250vh
 * 
 * Introduces Callbird's AI intelligence layer that understands
 * customer intent, context, and routing decisions.
 */
export default function Scene07TheIntelligence() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const subheadingRef = useRef<HTMLParagraphElement>(null);
  const capabilitiesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !subheadingRef.current || !capabilitiesRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene07}`,
          scrub: 0.6,
        },
      });

      // Fade in heading (0% → 20%)
      tl.fromTo(
        headingRef.current,
        { opacity: 0, scale: 0.9 },
        { opacity: 1, scale: 1, duration: 0.2, ease: 'power2.out' }
      );

      // Fade in subheading (20% → 35%)
      tl.fromTo(
        subheadingRef.current,
        { opacity: 0 },
        { opacity: 1, duration: 0.15, ease: 'power2.out' }
      );

      // Fade in capabilities (35% → 70%)
      const capItems = capabilitiesRef.current ? Array.from(capabilitiesRef.current.querySelectorAll('.capability-item')) : [];
      capItems.forEach((item, index) => {
        tl.fromTo(
          item,
          { opacity: 0, x: 30 },
          { opacity: 1, x: 0, duration: 0.1, ease: 'power2.out' },
          `+=${index * 0.05}`
        );
      });

      // Hold (70% → 100%)
      tl.to({}, { duration: 0.3 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const capabilities = [
    'Intent classification',
    'Entity extraction',
    'Sentiment analysis',
    'Context synthesis',
    'Decision routing',
  ];

  return (
    <>
      {/* Cinematic frame sequence */}
      <CanvasFrameSequence
        clipPath="/cinematic/clip-03-intelligence/"
        frameCount={60}
        scrollTrigger="#scene-07"
        scrollStart="top top"
        scrollEnd={`+=${SCENE_HEIGHTS.scene07}`}
        zIndex={0}
      />

      {/* Text overlay */}
      <section
        id="scene-07"
        ref={sceneRef}
        className="relative flex items-center justify-center"
        style={{
          height: SCENE_HEIGHTS.scene07,
          backgroundColor: 'transparent',
        }}
      >
        <div className="relative z-10 text-center px-4 max-w-4xl">
          <h2
            ref={headingRef}
            className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-6"
            style={{
              color: '#2DD4BF',
              textShadow: '0 4px 30px rgba(45, 212, 191, 0.6)',
            }}
          >
            Enter: The Intelligence Layer
          </h2>
          <p
            ref={subheadingRef}
            className="text-xl md:text-2xl font-light tracking-wide mb-12"
            style={{
              color: 'rgba(255, 255, 255, 0.9)',
              textShadow: '0 2px 10px rgba(0, 0, 0, 0.5)',
            }}
          >
            AI that understands, not just responds
          </p>

          <div ref={capabilitiesRef} className="space-y-3">
            {capabilities.map((cap, index) => (
              <div
                key={index}
                className="capability-item text-lg md:text-xl font-light"
                style={{
                  color: 'rgba(45, 212, 191, 0.8)',
                  textShadow: '0 2px 10px rgba(45, 212, 191, 0.3)',
                }}
              >
                → {cap}
              </div>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
