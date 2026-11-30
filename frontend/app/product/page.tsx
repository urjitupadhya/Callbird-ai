import type { Metadata } from 'next';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

export const metadata: Metadata = {
  title: 'Product | Callbird',
  description: 'How Callbird answers calls, enforces policy, and keeps a verifiable audit trail.',
};

const STEPS = [
  {
    title: 'Answer',
    body: 'A natural-sounding agent picks up every call, in the caller’s language, on your existing phone numbers.',
  },
  {
    title: 'Understand',
    body: 'The model interprets intent and gathers the details it needs. It can ask, summarize, and clarify.',
  },
  {
    title: 'Decide',
    body: 'Policy is evaluated in compiled code outside the prompt. The model proposes; the policy engine decides.',
  },
  {
    title: 'Approve',
    body: 'Actions above your limits route to a person with the full context, the reason, and the blast radius.',
  },
  {
    title: 'Act & prove',
    body: 'Approved actions execute once, then land in an immutable audit trail with the policy version attached.',
  },
];

export default function ProductPage() {
  return (
    <PageShell
      eyebrow="Product Architecture"
      title="A voice agent that can talk freely but cannot act freely."
      lede="Callbird separates conversation from authority. The model handles the call. Your policies decide what is allowed to happen."
    >
      <ol className="grid gap-4 md:grid-cols-5">
        {STEPS.map((step, index) => (
          <li key={step.title} className="rounded-2xl border border-gray-200 bg-white p-6 shadow-sm">
            <span className="font-mono text-xs font-bold text-[#2b8a7e] bg-[#e6f7f5] px-2 py-0.5 rounded">0{index + 1}</span>
            <h2 className="mt-3 font-display font-bold text-xl text-[#0c3547]">{step.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-gray-600">{step.body}</p>
          </li>
        ))}
      </ol>

      <div className="mt-12 grid gap-6 md:grid-cols-2">
        <section className="rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <span className="text-xl">🧠</span>
            <h2 className="font-display font-bold text-2xl text-[#0c3547]">What the model can do</h2>
          </div>
          <ul className="space-y-3 text-sm text-gray-600">
            <li className="flex items-start gap-2">
              <span className="text-emerald-500 font-bold">✓</span>
              <span>Understand intent, tone, dialect, and language context.</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-emerald-500 font-bold">✓</span>
              <span>Ask follow-up questions and confirm critical caller details.</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-emerald-500 font-bold">✓</span>
              <span>Draft a reply and propose candidate actions.</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-emerald-500 font-bold">✓</span>
              <span>Explain a policy decision to the caller in fluent, calm speech.</span>
            </li>
          </ul>
        </section>

        <section className="rounded-2xl border border-rose-200 bg-white p-8 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <span className="text-xl">🔒</span>
            <h2 className="font-display font-bold text-2xl text-[#0c3547]">What it can never do</h2>
          </div>
          <ul className="space-y-3 text-sm text-gray-600">
            <li className="flex items-start gap-2">
              <span className="text-rose-500 font-bold">✕</span>
              <span>Change a policy, bypass safety constraints, or raise its own limit.</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-rose-500 font-bold">✕</span>
              <span>Execute a refund, transfer, or database write without a verified policy decision.</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-rose-500 font-bold">✕</span>
              <span>Hide an action from the immutable, Merkle-sealed audit log.</span>
            </li>
            <li className="flex items-start gap-2">
              <span className="text-rose-500 font-bold">✕</span>
              <span>Self-approve any action designated for human-in-the-loop review.</span>
            </li>
          </ul>
        </section>
      </div>

      <div className="mt-12 rounded-2xl border border-gray-200 bg-white p-8 shadow-sm sm:flex sm:items-center sm:justify-between">
        <div>
          <h2 className="font-display font-bold text-2xl text-[#0c3547]">See it on a real call.</h2>
          <p className="mt-1 text-sm text-gray-600">The console runs a sample call end to end, including the live policy evaluation step.</p>
        </div>
        <div className="mt-5 flex flex-wrap gap-3 sm:mt-0">
          <Link href="/console" className="rounded-full bg-[#0c3547] text-white px-6 py-2.5 text-sm font-semibold hover:bg-[#071324] transition-colors">
            Launch the console
          </Link>
          <Link href="/contact" className="rounded-full border border-gray-300 text-gray-700 px-6 py-2.5 text-sm font-medium hover:border-gray-500 transition-colors">
            Book a demo
          </Link>
        </div>
      </div>
    </PageShell>
  );
}
