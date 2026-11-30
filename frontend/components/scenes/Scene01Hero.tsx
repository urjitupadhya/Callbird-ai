'use client';

import { useEffect, useRef } from 'react';
import { gsap } from 'gsap';
import Link from 'next/link';
import VideoBackground from '@/components/ui/VideoBackground';

export default function Scene01Hero() {
  const containerRef = useRef<HTMLDivElement>(null);
  const tagRef = useRef<HTMLDivElement>(null);
  const headlineRef = useRef<HTMLHeadingElement>(null);
  const subtitleRef = useRef<HTMLParagraphElement>(null);
  const ctaRef = useRef<HTMLDivElement>(null);
  const proofRef = useRef<HTMLDivElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Staggered reveal
    const tl = gsap.timeline({ delay: 0.8 });

    if (tagRef.current) {
      tl.fromTo(tagRef.current, { opacity: 0, y: -20 }, { opacity: 1, y: 0, duration: 0.6, ease: 'power3.out' });
    }

    if (headlineRef.current) {
      const words = headlineRef.current.querySelectorAll('.word');
      tl.fromTo(
        words,
        { opacity: 0, y: 50, rotationX: -45 },
        { opacity: 1, y: 0, rotationX: 0, duration: 0.9, stagger: 0.12, ease: 'power4.out' },
        '-=0.3'
      );
    }

    if (subtitleRef.current) {
      tl.fromTo(subtitleRef.current, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.7, ease: 'power3.out' }, '-=0.4');
    }

    if (ctaRef.current) {
      tl.fromTo(ctaRef.current.children, { opacity: 0, scale: 0.9, y: 20 }, { opacity: 1, scale: 1, y: 0, duration: 0.6, stagger: 0.1, ease: 'back.out(1.5)' }, '-=0.3');
    }

    if (proofRef.current) {
      tl.fromTo(proofRef.current, { opacity: 0 }, { opacity: 1, duration: 0.8 }, '-=0.2');
    }

    if (cardRef.current) {
      tl.fromTo(cardRef.current, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.8, ease: 'power3.out' }, '-=0.4');
    }
  }, []);

  return (
    <section
      ref={containerRef}
      className="relative min-h-screen flex flex-col items-center justify-center pt-24 pb-16 px-4 md:px-8 overflow-hidden"
      data-scene="1"
    >
      <VideoBackground sceneId={1} />

      <div className="text-center z-10 max-w-5xl mx-auto space-y-6 relative">
        {/* Top Pill Tag from Stitch */}
        <div ref={tagRef} className="inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full bg-[#0D1322]/80 border border-[#06B6D4]/30 backdrop-blur-md shadow-[0_0_20px_rgba(6,182,212,0.25)]">
          <span className="flex h-2 w-2 relative">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#10B981] opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-[#10B981]"></span>
          </span>
          <span className="font-mono text-[11px] text-[#DFE2EE] tracking-wider uppercase font-semibold">
            ZERO PROMPT LEAKAGE // POLICY IS NEVER IN THE PROMPT // CODE DECIDES
          </span>
          <span className="hidden sm:inline-block px-1.5 py-0.5 bg-[#06B6D4]/20 text-[#06B6D4] border border-[#06B6D4]/40 rounded font-mono text-[10px]">
            v4.2 PROD
          </span>
        </div>

        {/* Sculpted Monumental Headline */}
        <h1
          ref={headlineRef}
          className="font-display font-bold text-5xl sm:text-6xl md:text-8xl leading-[0.95] tracking-tight text-white"
          style={{ perspective: '1000px' }}
        >
          <span className="word inline-block drop-shadow-[0_0_30px_rgba(255,255,255,0.2)]">Every</span>{' '}
          <span className="word inline-block text-transparent bg-clip-text bg-gradient-to-r from-[#06B6D4] to-[#22D3EE] drop-shadow-[0_0_35px_rgba(6,182,212,0.6)]">call.</span>{' '}
          <br className="hidden sm:inline" />
          <span className="word inline-block drop-shadow-[0_0_30px_rgba(255,255,255,0.2)]">Answered.</span>{' '}
          <span className="word inline-block text-transparent bg-clip-text bg-gradient-to-r from-[#06B6D4] via-[#38BDF8] to-[#10B981] drop-shadow-[0_0_45px_rgba(16,185,129,0.7)]">Governed.</span>
        </h1>

        {/* Refined Sub-headline */}
        <p
          ref={subtitleRef}
          className="font-sans text-base sm:text-lg md:text-xl text-slate-300 max-w-2xl mx-auto leading-relaxed font-light"
          style={{ textShadow: '0 2px 20px rgba(0,0,0,0.8)' }}
        >
          Autonomous enterprise voice telephony where natural human speech meets zero-latency deterministic execution. The AI understands — the code decides.
        </p>

        {/* CTAs */}
        <div ref={ctaRef} className="flex flex-wrap items-center justify-center gap-4 pt-2">
          <Link
            href="/console"
            className="group px-8 py-3.5 rounded-full bg-gradient-to-r from-[#06B6D4] via-[#22D3EE] to-[#10B981] text-[#080C14] font-bold text-sm hover:shadow-[0_0_35px_rgba(6,182,212,0.7)] transition-all hover:scale-105 active:scale-95 flex items-center gap-2"
          >
            <span>Experience Live Governed Call</span>
            <span className="group-hover:translate-x-1 transition-transform">→</span>
          </Link>

          <Link
            href="/console"
            className="px-6 py-3.5 rounded-full bg-[#0D1322]/80 hover:bg-[#131B2E] border border-white/10 hover:border-[#06B6D4]/50 text-white font-mono text-xs backdrop-blur-md transition-all hover:scale-105 active:scale-95 flex items-center gap-2 shadow-lg"
          >
            <span className="text-[#06B6D4]">&lt;/&gt;</span>
            <span>Inspect Deterministic AST</span>
          </Link>
        </div>

        {/* Micro Trust Ribbon from Stitch */}
        <div ref={proofRef} className="pt-2 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs font-mono text-slate-400">
          <div className="flex items-center gap-1.5">
            <span className="text-[#10B981]">✓</span>
            <span>37/37 BENCHMARK SCENARIOS PASSED</span>
          </div>
          <span className="text-slate-600 hidden sm:inline">•</span>
          <div className="flex items-center gap-1.5">
            <span className="text-[#10B981]">✓</span>
            <span>MERKLE ROOT SIGNED (SHA-256)</span>
          </div>
          <span className="text-slate-600 hidden sm:inline">•</span>
          <div className="flex items-center gap-1.5">
            <span className="text-[#06B6D4]">⚡</span>
            <span>380ms GLASS-TO-GLASS</span>
          </div>
        </div>

        {/* Holographic Cockpit Card Preview */}
        <div ref={cardRef} className="pt-4 max-w-3xl mx-auto text-left">
          <div className="rounded-xl bg-[#0D1322]/90 border border-white/10 p-4 shadow-2xl backdrop-blur-xl relative overflow-hidden">
            <div className="absolute top-0 left-0 right-0 h-[2px] bg-gradient-to-r from-[#06B6D4] via-[#10B981] to-transparent" />
            
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[#1E293B] text-xs font-mono">
              <div className="flex items-center gap-3">
                <span className="px-2 py-0.5 rounded bg-[#181C24] text-[#06B6D4] border border-[#06B6D4]/30">#88921-LIVE</span>
                <span className="flex items-center gap-1 text-red-400 font-bold">
                  <span className="w-2 h-2 rounded-full bg-red-500 animate-ping" />
                  REC 04:12
                </span>
                <span className="text-slate-300 font-sans">Rajesh Sharma (+91 98765 43210)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[#10B981] bg-[#10B981]/10 px-2 py-0.5 rounded border border-[#10B981]/30">
                  Priya Hindi/Hinglish
                </span>
                <span className="text-[#06B6D4] bg-[#06B6D4]/10 px-2 py-0.5 rounded border border-[#06B6D4]/30">
                  ALLOW ( &lt;= )
                </span>
              </div>
            </div>

            <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="p-2.5 rounded bg-[#080C14] border border-[#1E293B]">
                <span className="font-mono text-[10px] text-slate-500 block mb-1">CALLER AUDIO EXTRACTED INTENT</span>
                <p className="text-slate-200 italic text-[11px]">
                  &ldquo;Screen flickered after latest update. Immediate replacement arrange kar do.&rdquo;
                </p>
                <div className="mt-1.5 flex gap-1 font-mono text-[9px]">
                  <span className="px-1.5 py-0.5 rounded bg-[#181C24] text-[#06B6D4]">[KB-WARRANTY-002]</span>
                  <span className="px-1.5 py-0.5 rounded bg-[#181C24] text-[#10B981]">[KB-REFUND-SEC-4]</span>
                </div>
              </div>

              <div className="p-2.5 rounded bg-[#080C14] border border-[#1E293B] font-mono text-[11px]">
                <span className="text-[10px] text-slate-500 block mb-1">DETERMINISTIC AST ROUTER</span>
                <code className="text-[#10B981] block leading-relaxed">
                  if (claim.amount &lt;= 250.00) &#123;<br />
                  &nbsp;&nbsp;return PolicyDecision.ALLOW;<br />
                  &#125;
                </code>
                <div className="mt-1 text-[9px] text-slate-400 flex items-center justify-between">
                  <span>SHA-256: 0x8f3c4e91...</span>
                  <span className="text-[#10B981] font-bold">COMMITTED ✓</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
