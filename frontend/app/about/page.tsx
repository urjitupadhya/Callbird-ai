import type { Metadata } from 'next';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

export const metadata: Metadata = {
  title: 'About | Callbird AI',
  description: 'The mission, architecture, and team behind governed voice telephony agents.',
};

const VALUES = [
  {
    title: 'Outside-the-Prompt Governance',
    desc: 'Never put business rules, financial limits, or regulatory boundaries into an LLM prompt. If code cannot enforce it deterministically, an AI shouldn’t execute it.',
  },
  {
    title: 'Deterministic State & Idempotency',
    desc: 'Every telephony action generates an immutable fingerprint. Retries, packet loss, or network glitches will never trigger duplicate database writes or double charges.',
  },
  {
    title: 'Human-in-the-Loop Sovereign Control',
    desc: 'High-risk operations and consequential schedule mutations always require human supervisor sign-off before state changes occur.',
  },
  {
    title: 'True Multilingual Equality',
    desc: 'First-class neural acoustics and exact entity normalization across Arabic, German, Hindi, Hinglish, and English without language drift.',
  },
];

const MILESTONES = [
  { year: '2024', event: 'Founded with the core thesis: "Split the Mouth from the Brain".' },
  { year: '2025', event: 'Released AST-compiled zero-trust policy engine & Merkle audit ledger.' },
  { year: '2026', event: 'BMW ConnectedDrive Concierge deployment; 105/105 frozen benchmarks passed.' },
];

export default function AboutPage() {
  return (
    <PageShell
      eyebrow="Company"
      title="Voice AI That Can Never Go Rogue"
      lede="We build enterprise telephony agents for mission-critical automotive and customer service environments where hallucinations and unauthorized actions are unacceptable."
    >
      <div className="space-y-16">
        {/* Mission Statement */}
        <section className="bg-white rounded-2xl border border-gray-200 p-8 sm:p-12 shadow-sm">
          <span className="text-xs font-mono font-bold uppercase tracking-widest text-[#00a3e0] mb-2 block">
            Our Purpose
          </span>
          <h2 className="text-2xl sm:text-3xl font-bold text-[#0c3547] mb-4 font-display">
            The Voice May Converse, but Immutable Code Must Authorize
          </h2>
          <p className="text-gray-700 leading-relaxed text-base sm:text-lg mb-6">
            In traditional generative voice systems, business logic lives inside prompt instructions. When a customer speaks convincingly or uses prompt injections, the LLM folds. At Callbird, the LLM is strictly the conversational interface—it submits typed action proposals, and pure Python AST code evaluates limits, quotas, and permissions outside the model.
          </p>
          <div className="flex flex-wrap gap-4 pt-2">
            <Link
              href="/product"
              className="inline-flex items-center px-5 py-2.5 bg-[#0c3547] text-white rounded-lg text-sm font-semibold hover:bg-[#15465c] transition-colors"
            >
              Explore Architecture →
            </Link>
            <Link
              href="/console"
              className="inline-flex items-center px-5 py-2.5 border border-[#0c3547] text-[#0c3547] rounded-lg text-sm font-semibold hover:bg-gray-50 transition-colors"
            >
              Test Live Console
            </Link>
          </div>
        </section>

        {/* Core Principles */}
        <section>
          <div className="text-center max-w-2xl mx-auto mb-10">
            <h2 className="text-2xl sm:text-3xl font-bold text-[#0c3547] font-display">
              Our Core Principles
            </h2>
            <p className="text-gray-600 mt-2 text-sm sm:text-base">
              Non-negotiable architectural tenets engineered into every line of code.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {VALUES.map((v) => (
              <div
                key={v.title}
                className="bg-white p-6 sm:p-8 rounded-2xl border border-gray-200 shadow-sm hover:border-[#00a3e0]/40 transition-all"
              >
                <h3 className="font-bold text-lg text-[#0c3547] mb-2">{v.title}</h3>
                <p className="text-sm text-gray-600 leading-relaxed">{v.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Milestones */}
        <section className="bg-white rounded-2xl border border-gray-200 p-8 sm:p-10 shadow-sm">
          <h2 className="text-xl sm:text-2xl font-bold text-[#0c3547] mb-6 font-display">
            Journey &amp; Traction
          </h2>
          <div className="space-y-6">
            {MILESTONES.map((m) => (
              <div key={m.year} className="flex items-start gap-4 pb-6 border-b border-gray-100 last:border-none last:pb-0">
                <span className="font-mono text-sm font-bold text-[#00a3e0] bg-blue-50 px-2.5 py-1 rounded">
                  {m.year}
                </span>
                <p className="text-sm text-gray-700 leading-relaxed pt-0.5">{m.event}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </PageShell>
  );
}

