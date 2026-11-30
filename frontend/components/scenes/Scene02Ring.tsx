'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

export default function Scene02Ring() {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const phones = containerRef.current ? Array.from(containerRef.current.querySelectorAll('.phone')) : [];

    // Scroll-triggered zoom
    gsap.timeline({
      scrollTrigger: {
        trigger: containerRef.current,
        start: 'top top',
        end: 'bottom top',
        scrub: 0.6,
      },
    })
    .fromTo(
      phones,
      { scale: 0.5, opacity: 0 },
      { scale: 1, opacity: 1, stagger: 0.02 }
    );

  }, []);

  return (
    <section
      ref={containerRef}
      className="relative min-h-[150vh] flex items-center justify-center overflow-hidden"
      data-scene="2"
    >
      <div className="text-center z-10 max-w-4xl px-6">
        <h2 className="display-text text-6xl md:text-8xl mb-6 text-callbird-teal">
          The Ring
        </h2>
        <p className="text-2xl text-text-primary mb-4">
          Customers don't want a menu. They want an answer.
        </p>
        <p className="text-lg text-text-muted">
          Appointments. Warranty claims. Refunds. Tech questions. At any hour.
        </p>
      </div>

      {/* Phone grid */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none perspective-[1000px]">
        <div className="grid grid-cols-6 gap-8">
          {Array.from({ length: 36 }).map((_, i) => (
            <div
              key={i}
              className="phone w-12 h-12 rounded-lg bg-callbird-teal/20 flex items-center justify-center"
            >
              <span className="text-2xl animate-pulse">📞</span>
            </div>
          ))}
        </div>
      </div>

      {/* Counter */}
      <div className="absolute bottom-20 left-1/2 -translate-x-1/2 glass px-6 py-3 rounded-full">
        <span className="mono-text text-callbird-teal text-2xl">
          <span className="animate-[count_2s_ease-out_infinite]">247</span> calls waiting
        </span>
      </div>
    </section>
  );
}
