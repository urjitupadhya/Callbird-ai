import Link from 'next/link';
import type { ReactNode } from 'react';
import TopBanner from '@/components/landing/TopBanner';
import Navbar from '@/components/landing/Navbar';
import Footer from '@/components/landing/Footer';

export { TopBanner, Navbar, Footer };

/**
 * Clean enterprise PageShell for marketing and content pages.
 * Replaces old dark sci-fi chrome with the clean ivory/white Callbird enterprise design.
 */
export function PageShell({
  eyebrow,
  title,
  lede,
  children,
}: {
  eyebrow: string;
  title: string;
  lede: string;
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen bg-[#faf8f5] text-gray-900 flex flex-col justify-between">
      <div>
        <TopBanner />
        <Navbar />
        
        {/* Page Hero Header */}
        <section className="bg-gradient-to-b from-[#071324] via-[#0a1c33] to-[#0e2642] text-white py-16 sm:py-20 px-4 sm:px-6 lg:px-8 border-b border-gray-100">
          <div className="max-w-5xl mx-auto">
            <span className="inline-block text-xs uppercase tracking-widest font-semibold text-[#4fd1c5] bg-[#4fd1c5]/10 border border-[#4fd1c5]/30 px-3 py-1 rounded-full mb-4">
              {eyebrow}
            </span>
            <h1 className="text-3xl sm:text-4xl md:text-5xl font-bold leading-tight font-display tracking-tight text-white mb-4">
              {title}
            </h1>
            <p className="text-base sm:text-lg text-gray-300 max-w-2xl leading-relaxed">
              {lede}
            </p>
          </div>
        </section>

        {/* Content Body */}
        <main id="main-content" className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-16">
          {children}
        </main>
      </div>

      <Footer />
    </div>
  );
}
