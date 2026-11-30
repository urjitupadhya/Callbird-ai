'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { VOICES } from '@/lib/constants';

export default function Scene03Promise() {
  const containerRef = useRef<HTMLDivElement>(null);
  const marqueeRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current || !marqueeRef.current) return;

    // Scroll-controlled horizontal marquee
    gsap.to(marqueeRef.current, {
      x: '-50%',
      scrollTrigger: {
        trigger: containerRef.current,
        start: 'top top',
        end: 'bottom top',
        scrub: 0.6,
      },
    });

  }, []);

  return (
    <section
      ref={containerRef}
      className="relative min-h-[120vh] flex items-center justify-center overflow-hidden"
      data-scene="3"
    >
      <div className="text-center z-10 max-w-3xl px-6">
        <h2 className="display-text text-6xl md:text-8xl mb-6 text-callbird-teal">
          The Promise of AI
        </h2>
        <p className="text-2xl text-text-primary">
          AI can finally sound human.
        </p>
        <p className="text-lg text-text-muted mt-4">
          Ten lifelike voices. Real-time. Always available.
        </p>
      </div>

      {/* Voice waveform background */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none opacity-20">
        <svg width="100%" height="200" viewBox="0 0 1200 200">
          <path
            d="M 0 100 Q 150 50, 300 100 T 600 100 T 900 100 T 1200 100"
            stroke="#2DD4BF"
            strokeWidth="4"
            fill="none"
            className="animate-pulse"
          />
        </svg>
      </div>

      {/* Scrolling voice chips */}
      <div className="absolute bottom-20 w-full overflow-hidden">
        <div ref={marqueeRef} className="flex gap-4 whitespace-nowrap">
          {/* Duplicate for seamless loop */}
          {[...VOICES, ...VOICES].map((voice, i) => (
            <div
              key={i}
              className="glass px-6 py-3 rounded-full text-callbird-teal font-medium"
            >
              🎙️ {voice}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
