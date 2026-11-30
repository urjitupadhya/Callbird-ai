'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import CanvasFrameSequence from '../canvas/CanvasFrameSequence';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 15: The Resolution
 * Duration: 300vh, Uses clip-07
 */
export default function Scene15TheResolution() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const msgRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !msgRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene15}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.25 });
      tl.fromTo(msgRef.current, { opacity: 0, scale: 0.95 }, { opacity: 1, scale: 1, duration: 0.25 });
      tl.to({}, { duration: 0.5 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <>
      <CanvasFrameSequence
        clipPath="/cinematic/clip-07-resolution/"
        frameCount={30}
        scrollTrigger="#scene-15"
        scrollStart="top top"
        scrollEnd={`+=${SCENE_HEIGHTS.scene15}`}
        zIndex={0}
      />

      <section
        id="scene-15"
        ref={sceneRef}
        className="relative flex items-center justify-center"
        style={{ height: SCENE_HEIGHTS.scene15, backgroundColor: 'transparent' }}
      >
        <div className="relative z-10 text-center px-4 max-w-4xl">
          <h2
            ref={headingRef}
            className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-12"
            style={{ color: '#FFFFFF', textShadow: '0 4px 20px rgba(0, 0, 0, 0.5)' }}
          >
            Trust restored
          </h2>

          <div
            ref={msgRef}
            className="p-8 rounded-lg text-left max-w-lg mx-auto"
            style={{
              backgroundColor: 'rgba(255, 255, 255, 0.95)',
              boxShadow: '0 10px 50px rgba(45, 212, 191, 0.3)',
            }}
          >
            <p className="text-base md:text-lg mb-4" style={{ color: '#05070D' }}>
              ✓ Your refund of <strong>$127.50</strong> has been processed.
            </p>
            <p className="text-sm" style={{ color: 'rgba(5, 7, 13, 0.6)' }}>
              Funds will arrive in 3-5 business days. Thank you for your patience.
            </p>
          </div>
        </div>
      </section>
    </>
  );
}
