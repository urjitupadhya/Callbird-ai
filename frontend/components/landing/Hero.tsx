import Link from 'next/link';

/**
 * Dark navy hero section with bold typography and dual CTAs.
 * Directly inspired by Soroco's "Human + Agents" hero.
 * Features a subtle particle-dot pattern via CSS background.
 */
export default function Hero() {
  return (
    <section className="relative overflow-hidden bg-gradient-to-b from-[#071324] via-[#0a1c33] to-[#0e2642]">
      {/* Subtle dot-grid overlay */}
      <div
        className="absolute inset-0 opacity-20"
        style={{
          backgroundImage: `radial-gradient(circle, rgba(79, 209, 197, 0.3) 1px, transparent 1px)`,
          backgroundSize: '40px 40px',
        }}
      />

      {/* Subtle teal glow at bottom */}
      <div className="absolute bottom-0 left-1/2 -translate-x-1/2 w-[800px] h-[300px] bg-[#4fd1c5] opacity-[0.07] rounded-full blur-[120px]" />

      <div className="relative max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-28 sm:py-36 lg:py-44 text-center">
        {/* Bold headline — italic serif style like Soroco */}
        <h1 className="text-white font-bold text-4xl sm:text-5xl md:text-6xl lg:text-7xl leading-[1.1] tracking-tight mb-4">
          <span className="italic font-serif">Every Call.</span>
          <br />
          <span className="text-white/90">Answered. Governed. Audited.</span>
        </h1>

        {/* Subtitle */}
        <p className="text-gray-300 text-base sm:text-lg md:text-xl max-w-2xl mx-auto mt-6 mb-10 leading-relaxed">
          See how autonomous voice agents handle real calls today.
          <br className="hidden sm:block" />
          Ground every agent in policy. Validate before you deploy.
        </p>

        {/* Dual CTA buttons */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 sm:gap-4">
          <Link
            href="/console?onboard=true"
            className="inline-flex items-center px-7 py-3.5 bg-white text-[#0c3547] rounded-lg text-sm font-semibold hover:bg-gray-100 transition-colors shadow-lg shadow-white/10"
          >
            See how it works
          </Link>
          <Link
            href="/contact"
            className="inline-flex items-center px-7 py-3.5 bg-transparent text-white border border-white/30 rounded-lg text-sm font-medium hover:border-white/60 transition-colors"
          >
            Book a demo →
          </Link>
        </div>
      </div>
    </section>
  );
}

