'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import Link from 'next/link';
import ThemeToggle from './ThemeToggle';
import { audioManager } from '@/lib/audio-manager';

export default function Header() {
  const [soundEnabled, setSoundEnabled] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 50);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const toggleSound = () => {
    const newMuteState = audioManager.toggleMute();
    setSoundEnabled(!newMuteState);
    if (!newMuteState) {
      setTimeout(() => audioManager.play('success'), 100);
    }
  };

  return (
    <motion.header
      initial={{ y: -100, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.8, delay: 0.2, ease: 'easeOut' }}
      className={`fixed top-0 left-0 w-full z-50 px-4 sm:px-8 py-3.5 transition-all duration-300 ${
        scrolled ? 'bg-[#080C14]/90 backdrop-blur-xl shadow-2xl border-b border-white/5' : ''
      }`}
    >
      <div className="flex items-center justify-between max-w-7xl mx-auto">
        {/* Logo */}
        <Link
          href="/"
          className="flex items-center gap-2.5 group cursor-pointer"
          onMouseEnter={() => soundEnabled && audioManager.play('hover')}
        >
          <div className="w-9 h-9 rounded-full bg-gradient-to-br from-[#06B6D4] to-[#10B981] flex items-center justify-center shadow-[0_0_18px_rgba(6,182,212,0.5)] group-hover:shadow-[0_0_25px_rgba(6,182,212,0.8)] transition-all">
            <span className="text-lg">⚡</span>
          </div>
          <span className="font-display text-xl font-bold text-white tracking-tight">
            Callbird<span className="text-[#06B6D4]">.</span>
          </span>
        </Link>

        {/* Center Telemetry Pill */}
        <div className="hidden xl:flex items-center gap-2 px-3.5 py-1 bg-[#0D1322]/80 border border-white/10 rounded-full text-xs font-mono backdrop-blur-md shadow-md">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#10B981] opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-[#10B981]"></span>
          </span>
          <span className="text-slate-300">99.99% GOVERNED UPTIME</span>
          <span className="text-slate-600">•</span>
          <span className="text-[#10B981] font-medium">±0.42ms LATENCY</span>
        </div>

        {/* Right controls */}
        <div className="flex items-center gap-3">
          {/* Audio Waveform Indicator */}
          <div className="hidden md:flex items-center gap-2 px-2.5 py-1 bg-[#0D1322]/80 border border-white/10 rounded-full font-mono text-xs">
            <span className="text-slate-400 text-[10px]">CH1/CH2</span>
            <div className="flex items-end gap-[2px] h-3.5 w-6 px-0.5">
              <span className="w-[2px] bg-[#06B6D4] rounded-full h-2 animate-pulse"></span>
              <span className="w-[2px] bg-[#22D3EE] rounded-full h-3.5 animate-pulse delay-75"></span>
              <span className="w-[2px] bg-[#06B6D4] rounded-full h-1.5 animate-pulse delay-150"></span>
              <span className="w-[2px] bg-[#10B981] rounded-full h-3 animate-pulse delay-200"></span>
            </div>
            <span className="text-[#06B6D4] text-[11px]">-14.2dB</span>
          </div>

          {/* Sound toggle */}
          <button
            onClick={toggleSound}
            className={`w-9 h-9 rounded-full flex items-center justify-center transition-all ${
              soundEnabled 
                ? 'border border-[#06B6D4] bg-[#06B6D4]/20 text-white shadow-[0_0_15px_rgba(6,182,212,0.4)]' 
                : 'border border-white/10 bg-[#0D1322] text-slate-400 hover:text-white'
            }`}
            aria-label={soundEnabled ? 'Mute' : 'Unmute'}
          >
            <span className="text-sm">{soundEnabled ? '🔊' : '🔇'}</span>
          </button>

          {/* Theme toggle */}
          <div onMouseEnter={() => soundEnabled && audioManager.play('hover')}>
            <ThemeToggle />
          </div>

          {/* Launch Console CTA - Never clipped */}
          <Link
            href="/console"
            className="px-4 sm:px-5 py-2 rounded-full bg-gradient-to-r from-[#06B6D4] via-[#22D3EE] to-[#10B981] text-[#080C14] font-bold text-xs hover:shadow-[0_0_25px_rgba(6,182,212,0.6)] transition-all cursor-pointer whitespace-nowrap flex items-center gap-1.5 hover:scale-105 active:scale-95 flex-shrink-0"
          >
            <span>Launch Console</span>
            <span>↗</span>
          </Link>
        </div>
      </div>
    </motion.header>
  );
}
