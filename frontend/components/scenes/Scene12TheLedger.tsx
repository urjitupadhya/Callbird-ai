'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SCENE_HEIGHTS } from '@/lib/constants';

/**
 * Scene 12: The Ledger
 * Duration: 400vh (pinned)
 * Message: "Every action, auditable"
 */
export default function Scene12TheLedger() {
  const sceneRef = useRef<HTMLDivElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const ledgerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!sceneRef.current || !headingRef.current || !ledgerRef.current) return;

    const ctx = gsap.context(() => {
      ScrollTrigger.create({
        trigger: sceneRef.current,
        start: 'top top',
        end: `+=${SCENE_HEIGHTS.scene12}`,
        pin: true,
        anticipatePin: 1,
      });

      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: sceneRef.current,
          start: 'top top',
          end: `+=${SCENE_HEIGHTS.scene12}`,
          scrub: 0.6,
        },
      });

      tl.fromTo(headingRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.2 });

      const entries = ledgerRef.current ? Array.from(ledgerRef.current.querySelectorAll('.ledger-entry')) : [];
      entries.forEach((entry, i) => {
        tl.fromTo(
          entry,
          { opacity: 0, x: -50 },
          { opacity: 1, x: 0, duration: 0.1 },
          `+=${i * 0.08}`
        );
      });

      tl.to({}, { duration: 0.3 });
    }, sceneRef);

    return () => ctx.revert();
  }, []);

  const entries = [
    { time: '14:23:11', event: 'POLICY_CHECK', status: 'PASSED', detail: 'Refund within 30 days' },
    { time: '14:23:12', event: 'APPROVAL_REQUESTED', status: 'PENDING', detail: 'Supervisor: Sarah' },
    { time: '14:23:45', event: 'APPROVAL_GRANTED', status: 'APPROVED', detail: 'Amount: $127.50' },
    { time: '14:23:46', event: 'REFUND_INITIATED', status: 'EXECUTING', detail: 'Transaction ID: TXN-4821' },
    { time: '14:23:47', event: 'CRM_UPDATED', status: 'SUCCESS', detail: 'Zammad ticket #12345' },
  ];

  return (
    <section
      id="scene-12"
      ref={sceneRef}
      className="relative flex items-center justify-center"
      style={{ height: SCENE_HEIGHTS.scene12, backgroundColor: '#05070D' }}
    >
      <div className="relative z-10 px-4 max-w-4xl w-full">
        <h2
          ref={headingRef}
          className="text-5xl md:text-6xl lg:text-7xl font-light tracking-tight mb-12 text-center"
          style={{ color: '#FFFFFF', textShadow: '0 4px 20px rgba(0, 0, 0, 0.5)' }}
        >
          Every action, auditable
        </h2>

        <div
          ref={ledgerRef}
          className="space-y-3 font-mono text-sm"
          style={{ color: '#2DD4BF' }}
        >
          {entries.map((entry, i) => (
            <div
              key={i}
              className="ledger-entry p-4 rounded-lg flex items-center gap-4"
              style={{
                backgroundColor: 'rgba(45, 212, 191, 0.05)',
                border: '1px solid rgba(45, 212, 191, 0.2)',
              }}
            >
              <div className="text-xs opacity-60">{entry.time}</div>
              <div className="font-bold">{entry.event}</div>
              <div
                className="ml-auto px-3 py-1 rounded text-xs"
                style={{
                  backgroundColor:
                    entry.status === 'SUCCESS'
                      ? 'rgba(45, 212, 191, 0.2)'
                      : entry.status === 'PENDING'
                      ? 'rgba(255, 255, 255, 0.1)'
                      : 'rgba(45, 212, 191, 0.1)',
                }}
              >
                {entry.status}
              </div>
              <div className="text-xs opacity-70">{entry.detail}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
