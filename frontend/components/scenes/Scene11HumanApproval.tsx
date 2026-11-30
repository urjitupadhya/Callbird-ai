'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import CanvasFrameSequence from '../canvas/CanvasFrameSequence';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 11: Human Approval
 * 
 * Visual: Approval interface with APPROVE/DENY buttons
 * Message: "The human layer"
 * Duration: 400vh (pinned)
 * 
 * Shows the critical human-in-the-loop approval gate for high-stakes decisions.
 */
export default function Scene11HumanApproval() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const descRef = useRef<HTMLParagraphElement>(null);
  const cardsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !descRef.current || !cardsRef.current) return;

    const ctx = gsap.context(() => {
      ScrollTrigger.create({
        trigger: sceneRef.current,
        start: 'top top',
        end: `+=${SCENE_HEIGHTS.scene11}`,
        pin: true,
        anticipatePin: 1,
      });

      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene11}`,
          scrub: 0.6,
        },
      });

      // Fade in heading (0% → 15%)
      tl.fromTo(
        headingRef.current,
        { opacity: 0, y: 40 },
        { opacity: 1, y: 0, duration: 0.15, ease: 'power2.out' }
      );

      // Fade in description (15% → 25%)
      tl.fromTo(
        descRef.current,
        { opacity: 0 },
        { opacity: 1, duration: 0.1, ease: 'power2.out' }
      );

      // Fade in cards (25% → 70%)
      const cards = cardsRef.current ? Array.from(cardsRef.current.querySelectorAll('.approval-card')) : [];
      cards.forEach((card, index) => {
        tl.fromTo(
          card,
          { opacity: 0, y: 30, scale: 0.95 },
          { opacity: 1, y: 0, scale: 1, duration: 0.15, ease: 'power2.out' },
          `+=${index * 0.1}`
        );
      });

      // Hold (70% → 100%)
      tl.to({}, { duration: 0.3 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <>
      <CanvasFrameSequence
        clipPath="/cinematic/clip-05-approval/"
        frameCount={40}
        scrollTrigger="#scene-11"
        scrollStart="top top"
        scrollEnd={`+=${SCENE_HEIGHTS.scene11}`}
        zIndex={0}
      />

      <section
        id="scene-11"
        ref={sceneRef}
        className="relative flex items-center justify-center"
        style={{ height: SCENE_HEIGHTS.scene11, backgroundColor: 'transparent' }}
      >
        <div className="relative z-10 text-center px-4 max-w-5xl">
          <h2
            ref={headingRef}
            className="text-6xl md:text-7xl lg:text-8xl font-light tracking-tight mb-6"
            style={{
              color: '#FFFFFF',
              textShadow: '0 4px 20px rgba(0, 0, 0, 0.5)',
            }}
          >
            The human layer
          </h2>
          <p
            ref={descRef}
            className="text-xl md:text-2xl font-light tracking-wide mb-16"
            style={{
              color: '#2DD4BF',
              textShadow: '0 2px 10px rgba(0, 0, 0, 0.5)',
            }}
          >
            High-stakes decisions require human judgment
          </p>

          <div ref={cardsRef} className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[
              { emoji: '💰', label: 'Refund $500', risk: 'Medium' },
              { emoji: '🔐', label: 'Password Reset', risk: 'High' },
              { emoji: '🗓️', label: 'Cancel Surgery', risk: 'Critical' },
            ].map((item, i) => (
              <div
                key={i}
                className="approval-card p-6 rounded-lg"
                style={{
                  backgroundColor: 'rgba(255, 255, 255, 0.05)',
                  border: '2px solid rgba(45, 212, 191, 0.2)',
                  backdropFilter: 'blur(10px)',
                }}
              >
                <div className="text-5xl mb-4">{item.emoji}</div>
                <div className="text-lg font-light mb-2" style={{ color: '#FFFFFF' }}>
                  {item.label}
                </div>
                <div
                  className="text-xs uppercase tracking-wider"
                  style={{
                    color: item.risk === 'Critical' ? '#FF4444' : '#2DD4BF',
                  }}
                >
                  Risk: {item.risk}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
