'use client';

import Link from 'next/link';
import { useStory } from '@/lib/store';

const NAV = [
  { href: '/product', label: 'Product' },
  { href: '/pricing', label: 'Pricing' },
  { href: '/security', label: 'Security' },
];

/**
 * Fixed header with public navigation and experience controls.
 */
export default function Header() {
  const { soundOn, reducedMotion, setSoundOn, setReducedMotion } = useStory();

  return (
    <header
      className="fixed top-0 left-0 right-0 z-40 px-4 py-3 sm:px-6 sm:py-4 flex items-center justify-between gap-4"
      style={{
        backdropFilter: 'blur(12px)',
        backgroundColor: 'rgba(5, 7, 13, 0.72)',
      }}
    >
      <div className="flex items-center gap-6">
        <Link href="/" className="font-display text-xl text-primary-teal" aria-label="Callbird home">
          Callbird
        </Link>
        <nav aria-label="Main" className="hidden md:flex items-center gap-5 text-sm text-text-muted">
          {NAV.map((item) => (
            <Link key={item.href} href={item.href} className="hover:text-text-main transition-colors">
              {item.label}
            </Link>
          ))}
        </nav>
      </div>

      <div className="flex items-center gap-2 sm:gap-3 text-sm">
        <button
          onClick={() => setSoundOn(!soundOn)}
          className="hidden sm:block px-3 py-2 rounded-lg hover:bg-midnight-bg transition-colors"
          aria-label={soundOn ? 'Mute sound' : 'Unmute sound'}
        >
          {soundOn ? '🔊 Sound On' : '🔇 Sound Off'}
        </button>

        <button
          onClick={() => setReducedMotion(!reducedMotion)}
          className="hidden sm:block px-3 py-2 rounded-lg hover:bg-midnight-bg transition-colors"
          aria-label={reducedMotion ? 'Enable motion' : 'Reduce motion'}
        >
          {reducedMotion ? '⏸️ Reduced' : '▶️ Motion'}
        </button>

        <Link
          href="/console"
          className="px-4 py-2 rounded-full bg-primary-teal text-midnight-void font-medium hover:scale-105 transition-transform whitespace-nowrap"
        >
          Launch console
        </Link>
      </div>
    </header>
  );
}
