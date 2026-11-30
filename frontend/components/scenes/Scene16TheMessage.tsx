'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 16: The Message
 * Duration: 250vh
 */
export default function Scene16TheMessage() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const msgRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !msgRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene16}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(msgRef.current, { opacity: 0, scale: 0.8 }, { opacity: 1, scale: 1, duration: 0.3 });
      tl.to({}, { duration: 0.7 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  return (
    <section
      id="scene-16"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{ height: SCENE_HEIGHTS.scene16, backgroundColor: '#05070D' }}
    >
      <h2
        ref={msgRef}
        className="text-6xl md:text-7xl lg:text-9xl font-light tracking-tight text-center px-4"
        style={{ color: '#FFFFFF', textShadow: '0 8px 40px rgba(255, 255, 255, 0.2)' }}
      >
        Every call. <br />
        <span style={{ color: '#2DD4BF' }}>Answered.</span> <br />
        Governed.
      </h2>
    </section>
  );
}
