'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import CanvasFrameSequence from '../canvas/CanvasFrameSequence';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 04: The Conversation
 * 
 * Visual: Cinematic close-up of incoming call lighting up
 * Message: "A customer calls"
 * Duration: 300vh (pinned)
 * 
 * This scene uses the first cinematic clip to establish the initiating event:
 * a customer reaching out for help. The frame sequence shows a smartphone
 * screen illuminating with an incoming call notification.
 */
export default function Scene04TheConversation() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const subheadingRef = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !subheadingRef.current) return;

    const ctx = gsap.context(() => {
      // Pin the scene
      ScrollTrigger.create({
        trigger: sceneRef.current,
        start: 'top top',
        end: `+=${SCENE_HEIGHTS.scene04}`,
        pin: true,
        anticipatePin: 1,
      });

      // Animate text in, hold, then fade out
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene04}`,
          scrub: 0.6,
        },
      });

      // Phase 1: Fade in (0% → 20%)
      tl.fromTo(
        [headingRef.current, subheadingRef.current],
        {
          opacity: 0,
          y: 40,
        },
        {
          opacity: 1,
          y: 0,
          duration: 0.2,
          ease: 'power2.out',
        }
      );

      // Phase 2: Hold (20% → 80%)
      tl.to({}, { duration: 0.6 });

      // Phase 3: Fade out (80% → 100%)
      tl.to([headingRef.current, subheadingRef.current], {
        opacity: 0,
        y: -40,
        duration: 0.2,
        ease: 'power2.in',
      });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <>
      {/* Cinematic frame sequence */}
      <CanvasFrameSequence
        clipPath="/cinematic/clip-01-signal/"
        frameCount={30}
        scrollTrigger="#scene-04"
        scrollStart="top top"
        scrollEnd={`+=${SCENE_HEIGHTS.scene04}`}
        zIndex={0}
      />

      {/* Text overlay */}
      <section
        id="scene-04"
        ref={sceneRef}
        className="relative flex items-center justify-center"
        style={{
          height: SCENE_HEIGHTS.scene04,
          backgroundColor: 'transparent', // Canvas provides background
        }}
      >
        <div className="relative z-10 text-center px-4">
          <h2
            ref={headingRef}
            className="text-6xl md:text-7xl lg:text-8xl font-light tracking-tight mb-6"
            style={{
              color: '#FFFFFF',
              textShadow: '0 4px 20px rgba(0, 0, 0, 0.5)',
            }}
          >
            A customer calls
          </h2>
          <p
            ref={subheadingRef}
            className="text-xl md:text-2xl font-light tracking-wide"
            style={{
              color: '#2DD4BF',
              textShadow: '0 2px 10px rgba(0, 0, 0, 0.5)',
            }}
          >
            The moment that matters
          </p>
        </div>
      </section>
    </>
  );
}
