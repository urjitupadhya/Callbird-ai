'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import CanvasFrameSequence from '../canvas/CanvasFrameSequence';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 05: The Deluge
 * 
 * Visual: Multiple phones lighting up simultaneously - the flood
 * Message: "The deluge begins"
 * Duration: 250vh
 * 
 * Shows the overwhelming scale of concurrent calls flooding the system,
 * establishing the problem that traditional call centers face.
 */
export default function Scene05TheDeluge() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const subheadingRef = useRef<HTMLParagraphElement>(null);
  const statsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !subheadingRef.current || !statsRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene05}`,
          scrub: 0.6,
        },
      });

      // Phase 1: Fade in heading (0% → 25%)
      tl.fromTo(
        headingRef.current,
        { opacity: 0, y: 40 },
        { opacity: 1, y: 0, duration: 0.25, ease: 'power2.out' }
      );

      // Phase 2: Fade in subheading (25% → 40%)
      tl.fromTo(
        subheadingRef.current,
        { opacity: 0, y: 30 },
        { opacity: 1, y: 0, duration: 0.15, ease: 'power2.out' }
      );

      // Phase 3: Fade in stats (40% → 60%)
      tl.fromTo(
        statsRef.current,
        { opacity: 0, y: 20 },
        { opacity: 1, y: 0, duration: 0.2, ease: 'power2.out' }
      );

      // Phase 4: Hold (60% → 100%)
      tl.to({}, { duration: 0.4 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <>
      {/* Cinematic frame sequence */}
      <CanvasFrameSequence
        clipPath="/cinematic/clip-02-deluge/"
        frameCount={45}
        scrollTrigger="#scene-05"
        scrollStart="top top"
        scrollEnd={`+=${SCENE_HEIGHTS.scene05}`}
        zIndex={0}
      />

      {/* Text overlay */}
      <section
        id="scene-05"
        ref={sceneRef}
        className="relative flex items-center justify-center"
        style={{
          height: SCENE_HEIGHTS.scene05,
          backgroundColor: 'transparent',
        }}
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
            The deluge begins
          </h2>
          <p
            ref={subheadingRef}
            className="text-2xl md:text-3xl font-light tracking-wide mb-12"
            style={{
              color: '#2DD4BF',
              textShadow: '0 2px 10px rgba(0, 0, 0, 0.5)',
            }}
          >
            Hundreds of concurrent conversations
          </p>
          
          <div
            ref={statsRef}
            className="grid grid-cols-3 gap-8 max-w-3xl mx-auto"
            style={{
              color: 'rgba(255, 255, 255, 0.7)',
              textShadow: '0 2px 10px rgba(0, 0, 0, 0.5)',
            }}
          >
            <div>
              <div className="text-4xl font-bold text-callbird-teal mb-2">847</div>
              <div className="text-sm uppercase tracking-wider">Active calls</div>
            </div>
            <div>
              <div className="text-4xl font-bold text-callbird-teal mb-2">12s</div>
              <div className="text-sm uppercase tracking-wider">Avg wait time</div>
            </div>
            <div>
              <div className="text-4xl font-bold text-callbird-teal mb-2">24/7</div>
              <div className="text-sm uppercase tracking-wider">Coverage needed</div>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
