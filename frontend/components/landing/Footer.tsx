import Link from 'next/link';

/**
 * Simple enterprise footer with navigation columns and copyright.
 */
export default function Footer() {
  return (
    <footer className="bg-[#0c3547] text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8 mb-12">
          {/* Company */}
          <div>
            <h4 className="font-bold text-sm mb-4 uppercase tracking-wider text-white/60">
              Product
            </h4>
            <ul className="space-y-2.5">
              <li>
                <Link href="/product" className="text-sm text-white/80 hover:text-white transition-colors">
                  Overview
                </Link>
              </li>
              <li>
                <Link href="/voice-catalog" className="text-sm text-white/80 hover:text-white transition-colors">
                  Voice Catalog
                </Link>
              </li>
              <li>
                <Link href="/pricing" className="text-sm text-white/80 hover:text-white transition-colors">
                  Pricing
                </Link>
              </li>
              <li>
                <Link href="/security" className="text-sm text-white/80 hover:text-white transition-colors">
                  Security
                </Link>
              </li>
            </ul>
          </div>

          {/* Resources */}
          <div>
            <h4 className="font-bold text-sm mb-4 uppercase tracking-wider text-white/60">
              Resources
            </h4>
            <ul className="space-y-2.5">
              <li>
                <Link href="/docs" className="text-sm text-white/80 hover:text-white transition-colors">
                  Documentation
                </Link>
              </li>
              <li>
                <Link href="/docs#api" className="text-sm text-white/80 hover:text-white transition-colors">
                  API Reference
                </Link>
              </li>
              <li>
                <Link href="/security#compliance" className="text-sm text-white/80 hover:text-white transition-colors">
                  Compliance
                </Link>
              </li>
            </ul>
          </div>

          {/* Company */}
          <div>
            <h4 className="font-bold text-sm mb-4 uppercase tracking-wider text-white/60">
              Company
            </h4>
            <ul className="space-y-2.5">
              <li>
                <Link href="/about" className="text-sm text-white/80 hover:text-white transition-colors">
                  About
                </Link>
              </li>
              <li>
                <Link href="/contact" className="text-sm text-white/80 hover:text-white transition-colors">
                  Contact
                </Link>
              </li>
              <li>
                <Link href="/privacy" className="text-sm text-white/80 hover:text-white transition-colors">
                  Privacy
                </Link>
              </li>
            </ul>
          </div>

          {/* CTA */}
          <div>
            <h4 className="font-bold text-sm mb-4 uppercase tracking-wider text-white/60">
              Get Started
            </h4>
            <p className="text-sm text-white/70 mb-4 leading-relaxed">
              Deploy governed voice agents in under 30 minutes.
            </p>
            <Link
              href="/console"
              className="inline-flex items-center px-5 py-2.5 bg-[#4fd1c5] text-[#0c3547] rounded-lg text-sm font-semibold hover:bg-[#38b2ac] transition-colors"
            >
              Launch console →
            </Link>
          </div>
        </div>

        {/* Bottom bar */}
        <div className="border-t border-white/10 pt-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <span className="font-bold text-lg tracking-tight font-display">CALLBIRD</span>
            <span className="text-[10px] text-white/40 uppercase tracking-wider">AI</span>
          </div>
          <p className="text-xs text-white/40">
            © {new Date().getFullYear()} Callbird AI. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}

