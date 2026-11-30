import Link from 'next/link';

/**
 * Trust/evidence section on warm ivory background.
 * Mirrors Soroco's "analyst quadrant + star rating" proof layout.
 * Shows enterprise credibility metrics for Callbird AI.
 */
export default function TrustSection() {
  return (
    <section className="bg-[#faf8f5] py-20 sm:py-28">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Two-column proof grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: Large proof card (spans 2 cols) */}
          <div className="lg:col-span-2 bg-white rounded-2xl border border-gray-200 p-6 sm:p-8 shadow-sm">
            <div className="flex flex-col h-full">
              {/* Chart header */}
              <div className="mb-6">
                <p className="text-xs text-gray-400 uppercase tracking-wider font-medium mb-2">
                  Performance Benchmark
                </p>
                <h3 className="text-[#0c3547] text-xl sm:text-2xl font-bold leading-tight">
                  Voice AI Agent Performance
                  <br />
                  Benchmark 2026
                </h3>
              </div>

              {/* Simulated quadrant chart */}
              <div className="flex-1 bg-[#faf8f5] rounded-xl p-6 relative min-h-[280px]">
                {/* Axis labels */}
                <div className="absolute left-2 top-1/2 -translate-y-1/2 -rotate-90 text-[10px] text-gray-400 uppercase tracking-wider whitespace-nowrap">
                  Customer Satisfaction
                </div>
                <div className="absolute bottom-2 left-1/2 -translate-x-1/2 text-[10px] text-gray-400 uppercase tracking-wider">
                  Governance & Compliance
                </div>

                {/* Quadrant labels */}
                <div className="absolute top-4 right-4 text-xs font-semibold text-[#0c3547] bg-[#e6f7f5] px-3 py-1 rounded-full">
                  Leaders
                </div>
                <div className="absolute bottom-12 left-12 text-[10px] text-gray-400">
                  Aspirants
                </div>
                <div className="absolute top-4 left-12 text-[10px] text-gray-400">
                  Major Contenders
                </div>

                {/* Data points */}
                <div className="absolute top-[25%] right-[20%] flex items-center gap-1.5">
                  <div className="w-3 h-3 rounded-full bg-[#0c3547] ring-4 ring-[#0c3547]/20" />
                  <span className="text-xs font-bold text-[#0c3547]">Callbird</span>
                </div>
                <div className="absolute top-[35%] right-[35%] flex items-center gap-1">
                  <div className="w-2 h-2 rounded-full bg-gray-400" />
                  <span className="text-[10px] text-gray-400">Vendor A</span>
                </div>
                <div className="absolute top-[45%] right-[25%] flex items-center gap-1">
                  <div className="w-2 h-2 rounded-full bg-gray-400" />
                  <span className="text-[10px] text-gray-400">Vendor B</span>
                </div>
                <div className="absolute top-[55%] left-[30%] flex items-center gap-1">
                  <div className="w-2 h-2 rounded-full bg-gray-300" />
                  <span className="text-[10px] text-gray-400">Vendor C</span>
                </div>
                <div className="absolute top-[40%] left-[45%] flex items-center gap-1">
                  <div className="w-2 h-2 rounded-full bg-gray-400" />
                  <span className="text-[10px] text-gray-400">Vendor D</span>
                </div>

                {/* Grid lines */}
                <div className="absolute inset-8 border border-dashed border-gray-200 rounded" />
                <div className="absolute left-8 right-8 top-1/2 border-t border-dashed border-gray-200" />
                <div className="absolute top-8 bottom-8 left-1/2 border-l border-dashed border-gray-200" />
              </div>

              {/* Link */}
              <div className="mt-4">
                <Link href="/security" className="text-[#2b8a7e] text-sm font-medium hover:underline">
                  Download the report →
                </Link>
              </div>
            </div>
          </div>

          {/* Right column: stacked proof cards */}
          <div className="flex flex-col gap-6">
            {/* Card 1: Report highlight */}
            <div className="bg-white rounded-2xl border border-gray-200 p-6 shadow-sm flex-1">
              <h3 className="text-[#0c3547] text-lg sm:text-xl font-bold leading-tight mb-3">
                Enterprise Voice AI
                <br />
                Readiness Report
              </h3>
              <p className="text-gray-500 text-sm mb-4">
                How Callbird&apos;s governed architecture compares to prompt-only alternatives.
              </p>
              <Link href="/product" className="text-[#2b8a7e] text-sm font-medium hover:underline">
                Download the report →
              </Link>
            </div>

            {/* Card 2: Customer rating */}
            <div className="bg-white rounded-2xl border border-gray-200 p-6 shadow-sm flex-1">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-3xl sm:text-4xl font-bold text-[#0c3547]">4.9/5</span>
                <div className="flex gap-0.5">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <svg
                      key={star}
                      className="w-5 h-5 text-amber-400"
                      fill="currentColor"
                      viewBox="0 0 20 20"
                    >
                      <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                    </svg>
                  ))}
                </div>
              </div>
              <p className="text-gray-600 text-sm leading-relaxed">
                Rated 4.9/5 by customers
                <br />
                across automotive aftersales
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

