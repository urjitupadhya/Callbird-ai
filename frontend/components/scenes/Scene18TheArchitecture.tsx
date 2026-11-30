'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 18: The Architecture
 * Duration: 200vh
 */
export default function Scene18TheArchitecture() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const layersRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !layersRef.current) return;

    const ctx = gsap.context(() => {
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene18}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.25 });

      const layers = layersRef.current ? Array.from(layersRef.current.querySelectorAll('.layer-item')) : [];
      layers.forEach((layer, i) => {
        tl.fromTo(layer, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.15 }, `+=${i * 0.1}`);
      });

      tl.to({}, { duration: 0.3 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const layers = [
    { num: '01', title: 'Voice Interface', desc: 'Natural conversation layer' },
    { num: '02', title: 'Intelligence Layer', desc: 'Intent classification & routing' },
    { num: '03', title: 'Policy Engine', desc: 'Code-enforced boundaries' },
    { num: '04', title: 'Approval Layer', desc: 'Human-in-the-loop gates' },
    { num: '05', title: 'Audit Ledger', desc: 'Immutable action log' },
  ];

  return (
    <section
      id="scene-18"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{ height: SCENE_HEIGHTS.scene18, backgroundColor: '#05070D' }}
    >
      <div className="relative z-10 px-4 max-w-3xl w-full">
        <h2
          ref={headingRef}
          className="text-5xl md:text-6xl font-light tracking-tight mb-12 text-center"
          style={{ color: '#FFFFFF' }}
        >
          Layered architecture
        </h2>

        <div ref={layersRef} className="space-y-4">
          {layers.map((layer, i) => (
            <div
              key={i}
              className="layer-item p-6 rounded-lg flex items-start gap-4"
              style={{
                backgroundColor: 'rgba(45, 212, 191, 0.05)',
                border: '1px solid rgba(45, 212, 191, 0.2)',
              }}
            >
              <div className="text-3xl font-bold text-callbird-teal">{layer.num}</div>
              <div>
                <div className="text-lg font-light mb-1" style={{ color: '#FFFFFF' }}>
                  {layer.title}
                </div>
                <div className="text-sm" style={{ color: 'rgba(255, 255, 255, 0.6)' }}>
                  {layer.desc}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
