'use client';

import { useState } from 'react';
import Link from 'next/link';

const NAV_ITEMS = [
  {
    label: 'Product',
    href: '/product',
    hasDropdown: true,
  },
  {
    label: 'Voice Catalog',
    href: '/voice-catalog',
    hasDropdown: false,
  },
  {
    label: 'Knowledge',
    href: '/knowledge',
    hasDropdown: false,
  },
  {
    label: 'Security',
    href: '/security',
    hasDropdown: false,
  },
  {
    label: 'Pricing',
    href: '/pricing',
    hasDropdown: true,
  },
  {
    label: 'Company',
    href: '/contact',
    hasDropdown: true,
  },
];

/**
 * Clean white navbar with Callbird AI logo and nav links.
 * Inspired by Soroco's enterprise-clean navigation bar.
 */
export default function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <nav className="sticky top-0 z-50 bg-white border-b border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2 shrink-0">
            <div className="flex flex-col leading-none">
              <span className="text-[#0c3547] font-bold text-xl tracking-tight font-display">
                CALL
              </span>
              <span className="text-[#0c3547] font-bold text-xl tracking-tight font-display -mt-1">
                BIRD
              </span>
            </div>
            <span className="text-[10px] text-gray-400 font-medium tracking-wider uppercase mt-1 hidden sm:block">
              AI
            </span>
          </Link>

          {/* Desktop Nav */}
          <div className="hidden md:flex items-center gap-8">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="text-sm text-gray-600 hover:text-[#0c3547] transition-colors flex items-center gap-1"
              >
                {item.label}
                {item.hasDropdown && (
                  <svg className="w-3.5 h-3.5 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                )}
              </Link>
            ))}
          </div>

          {/* CTA Buttons */}
          <div className="hidden md:flex items-center gap-2.5">
            <Link
              href="/console?onboard=true"
              className="text-xs px-3.5 py-2 bg-[#0c3547] text-white rounded-lg hover:bg-[#071324] transition-all font-medium flex items-center gap-1.5 shadow-sm"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-[#38bdf8] animate-pulse"></span>
              <span>View Console</span>
            </Link>
            <Link
              href="/login"
              className="text-sm px-3 py-2 text-gray-700 hover:text-[#0c3547] font-medium transition-colors"
            >
              Sign in
            </Link>
            <Link
              href="/contact"
              className="text-sm px-4 py-2 border border-[#0c3547] text-[#0c3547] rounded-full hover:bg-[#0c3547] hover:text-white transition-all font-medium"
            >
              Book a demo →
            </Link>
          </div>

          {/* Mobile Hamburger */}
          <button
            className="md:hidden p-2 text-gray-600"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Toggle menu"
          >
            {mobileOpen ? (
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            ) : (
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            )}
          </button>
        </div>
      </div>

      {/* Mobile Menu */}
      {mobileOpen && (
        <div className="md:hidden bg-white border-t border-gray-100 px-4 pb-4">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="block py-3 text-gray-600 hover:text-[#0c3547] text-sm border-b border-gray-50"
              onClick={() => setMobileOpen(false)}
            >
              {item.label}
            </Link>
          ))}
          <div className="pt-2 flex flex-col gap-2">
            <Link
              href="/console?onboard=true"
              className="block text-center text-sm px-5 py-2.5 bg-[#0c3547] text-white rounded-full font-medium"
              onClick={() => setMobileOpen(false)}
            >
              View Console (Live Demo)
            </Link>
            <Link
              href="/login"
              className="block text-center text-sm px-5 py-2.5 bg-gray-100 text-gray-700 rounded-full font-medium"
              onClick={() => setMobileOpen(false)}
            >
              Sign in
            </Link>
            <Link
              href="/contact"
              className="block text-center text-sm px-5 py-2.5 border border-[#0c3547] text-[#0c3547] rounded-full font-medium"
              onClick={() => setMobileOpen(false)}
            >
              Book a demo →
            </Link>
          </div>
        </div>
      )}
    </nav>
  );
}

