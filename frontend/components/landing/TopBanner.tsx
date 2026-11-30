import Link from 'next/link';

/**
 * Sticky announcement ribbon at the very top of the page.
 * Mirrors Soroco's teal banner with a "Read now →" CTA.
 */
export default function TopBanner() {
  return (
    <div className="bg-[#0c3547] text-white text-center text-sm py-2.5 px-4">
      <span className="opacity-90">
        Callbird AI now supports 14 production voices across 3 languages.
      </span>{' '}
      <Link
        href="/console?onboard=true"
        className="text-[#38bdf8] font-medium hover:underline ml-1"
      >
        Try it now →
      </Link>
    </div>
  );
}

