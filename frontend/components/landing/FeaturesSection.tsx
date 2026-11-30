import Link from 'next/link';

/**
 * Key features & Use Cases section.
 * Clean enterprise cards on dark navy background showing Callbird's core pillars,
 * autonomous use cases, and omnichannel telephony capabilities.
 */
export default function FeaturesSection() {
  const guarantees = [
    {
      icon: (
        <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
        </svg>
      ),
      title: 'Human-Like Voice AI',
      description:
        '14 production voices across 3 languages with sub-180ms latency. Sarvam Bulbul v3, ElevenLabs Turbo, and Cartesia Sonic stream natural voice with zero jitter.',
    },
    {
      icon: (
        <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
        </svg>
      ),
      title: 'Governed by Code (Zero-Trust AST)',
      description:
        'Policy is never in the prompt. Compiled AST rules enforce every authorization ceiling ($250 bound) and halt hallucinated promises before they leave the wire.',
    },
    {
      icon: (
        <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
        </svg>
      ),
      title: 'Full Audit Trail & Human Handover',
      description:
        'Every call, action, and policy intercept is cryptographically sealed to an immutable Merkle ledger, with seamless context-aware escalation to the human Operator Desk.',
    },
  ];

  const useCases = [
    {
      emoji: '📅',
      title: 'Appointment Scheduling',
      desc: 'Connect a calendar or dealership DMS; open slots book and confirm themselves autonomously.',
      tag: 'Automotive & Medical',
    },
    {
      emoji: '📦',
      title: 'COD & Order Confirmation',
      desc: 'Verify shipping addresses, confirm delivery availability, and drastically cut failed doorstep attempts.',
      tag: 'Retail & E-commerce',
    },
    {
      emoji: '🛡️',
      title: 'Warranty & Policy Claims',
      desc: 'Instantly check battery, powertrain, or vehicle warranty validity with outside-model AST limits.',
      tag: 'Claims & Aftersales',
    },
    {
      emoji: '🎯',
      title: 'Candidate & Lead Screening',
      desc: 'Qualify caller budget and prerequisites over the phone before escalating to your senior sales team.',
      tag: 'B2B & Recruitment',
    },
  ];

  return (
    <section className="bg-[#071324] py-20 sm:py-28 border-t border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center mb-14 sm:mb-16">
          <p className="text-[#38bdf8] text-xs uppercase tracking-wider font-semibold font-mono mb-3 bg-[#0284c7]/10 px-3 py-1 rounded-full inline-block border border-[#0284c7]/30">
            Enterprise Voice AI Infrastructure
          </p>
          <h2 className="text-white text-3xl sm:text-4xl md:text-5xl font-bold leading-tight font-display">
            Voice AI Agents That Resolve Customer Queries
          </h2>
          <p className="text-slate-400 text-sm sm:text-base max-w-2xl mx-auto mt-4 leading-relaxed">
            Callbird handles inbound & outbound calls in 10+ languages without losing customer context, backed by deterministic zero-trust governance.
          </p>
        </div>

        {/* Core Guarantees Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 sm:gap-8 mb-20">
          {guarantees.map((item) => (
            <div
              key={item.title}
              className="bg-[#0e2642]/60 border border-slate-700/60 rounded-2xl p-8 hover:border-[#38bdf8]/40 transition-colors shadow-sm"
            >
              <div className="text-[#38bdf8] mb-5">{item.icon}</div>
              <h3 className="text-white text-xl font-bold mb-3">{item.title}</h3>
              <p className="text-slate-300 text-sm leading-relaxed">{item.description}</p>
            </div>
          ))}
        </div>

        {/* Performance Metrics Bar */}
        <div className="bg-[#0a1a30] border border-slate-700/80 rounded-2xl p-8 mb-20">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-8 text-center divide-y sm:divide-y-0 sm:divide-x divide-slate-700/60">
            <div className="pt-4 sm:pt-0">
              <div className="text-3xl sm:text-4xl font-extrabold text-[#38bdf8] font-display">99.9%</div>
              <div className="text-xs uppercase font-semibold text-slate-400 mt-2 font-mono tracking-wider">AI Agent Availability</div>
              <p className="text-xs text-slate-400 mt-1 max-w-xs mx-auto">Always-on cloud telephony without queue downtime</p>
            </div>
            <div className="pt-6 sm:pt-0">
              <div className="text-3xl sm:text-4xl font-extrabold text-white font-display">70–85%</div>
              <div className="text-xs uppercase font-semibold text-slate-400 mt-2 font-mono tracking-wider">Automated Resolution</div>
              <p className="text-xs text-slate-400 mt-1 max-w-xs mx-auto">Routine bookings, warranty & FAQs solved autonomously</p>
            </div>
            <div className="pt-6 sm:pt-0">
              <div className="text-3xl sm:text-4xl font-extrabold text-[#38bdf8] font-display">≤ 280ms</div>
              <div className="text-xs uppercase font-semibold text-slate-400 mt-2 font-mono tracking-wider">Voice Response Time</div>
              <p className="text-xs text-slate-400 mt-1 max-w-xs mx-auto">Instant real-time conversation feel over 8kHz μ-law</p>
            </div>
          </div>
        </div>

        {/* Voice AI Agent In Action - Use Cases */}
        <div className="mb-16">
          <div className="text-center mb-10">
            <h3 className="text-white text-2xl sm:text-3xl font-bold font-display">
              Autonomous Voice Workflows Across Industries
            </h3>
            <p className="text-slate-400 text-xs sm:text-sm mt-2">
              Pre-configured workflows ready to connect to your SIP trunk, WhatsApp, and CRM.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {useCases.map((uc) => (
              <div
                key={uc.title}
                className="bg-[#0b1c33] border border-slate-700/60 rounded-xl p-6 hover:border-[#38bdf8]/50 transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="text-3xl mb-3">{uc.emoji}</div>
                  <span className="text-[10px] font-bold uppercase text-[#38bdf8] bg-[#0284c7]/15 px-2 py-0.5 rounded font-mono">
                    {uc.tag}
                  </span>
                  <h4 className="text-white font-bold text-base mt-2 mb-2">{uc.title}</h4>
                  <p className="text-slate-300 text-xs leading-relaxed">{uc.desc}</p>
                </div>
                <div className="mt-4 pt-3 border-t border-slate-700/50">
                  <Link
                    href="/console?onboard=true"
                    className="text-xs font-semibold text-[#38bdf8] hover:text-white transition-colors flex items-center gap-1"
                  >
                    <span>Test Workflow in Simulator</span>
                    <span>→</span>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Bottom CTA */}
        <div className="text-center pt-8 border-t border-slate-800">
          <p className="text-slate-400 text-sm mb-6">
            Tested on over 10,000+ daily simulated automotive and enterprise calls
          </p>
          <div className="flex flex-wrap justify-center gap-6 sm:gap-8 text-slate-500 text-xs uppercase font-mono tracking-wider">
            <span>SIP 2.0 Trunk</span>
            <span className="text-slate-700">•</span>
            <span>WebRTC Audio</span>
            <span className="text-slate-700">•</span>
            <span>WhatsApp Sync</span>
            <span className="text-slate-700">•</span>
            <span>Zero-Trust AST</span>
            <span className="text-slate-700">•</span>
            <span>LangGraph Core</span>
          </div>
        </div>
      </div>
    </section>
  );
}
