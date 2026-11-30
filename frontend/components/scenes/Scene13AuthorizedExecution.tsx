'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import CanvasFrameSequence from '../canvas/CanvasFrameSequence';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 13: Authorized Execution
 * Duration: 250vh, Uses clip-06
 */
export default function Scene13AuthorizedExecution() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const subRef = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !subRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene13}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, scale: 0.9 }, { opacity: 1, scale: 1, duration: 0.3 });
      tl.fromTo(subRef.current, { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.2 });
      tl.to({}, { duration: 0.5 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <>
      <CanvasFrameSequence
        clipPath="/cinematic/clip-06-execution/"
        frameCount={50}
        scrollTrigger="#scene-13"
        scrollStart="top top"
        scrollEnd={`+=${SCENE_HEIGHTS.scene13}`}
        zIndex={0}
      />

      <section
        id="scene-13"
        ref={sceneRef}
        className="relative flex items-center justify-center"
        style={{ height: SCENE_HEIGHTS.scene13, backgroundColor: 'transparent' }}
      >
        <div className="relative z-10 text-center px-4 max-w-4xl">
          <h2
            ref={headingRef}
            className="text-6xl md:text-7xl lg:text-8xl font-light tracking-tight mb-6"
            style={{ color: '#2DD4BF', textShadow: '0 4px 30px rgba(45, 212, 191, 0.6)' }}
          >
            Authorized execution
          </h2>
          <p
            ref={subRef}
            className="text-2xl md:text-3xl font-light"
            style={{ color: 'rgba(255, 255, 255, 0.9)', textShadow: '0 2px 10px rgba(0, 0, 0, 0.5)' }}
          >
            With confidence, not guesses
          </p>
        </div>
      </section>
    </>
  );
}
