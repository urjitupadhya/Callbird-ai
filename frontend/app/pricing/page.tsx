import type { Metadata } from 'next';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

export const metadata: Metadata = {
  title: 'Pricing | Callbird',
  description: 'Simple plans for governed AI voice agents. Start with a demo, scale when you are ready.',
};

const PLANS = [
  {
    name: 'Starter',
    price: '$99',
    period: 'per month',
    description: 'For a single team proving the workflow.',
    features: ['1,000 calls per month', '1 agent', '10 policies', 'Email support', '30-day audit history'],
    cta: 'Start with a demo',
    featured: false,
  },
  {
    name: 'Professional',
    price: '$299',
    period: 'per month',
    description: 'For teams running real call volume.',
    features: [
      '5,000 calls per month',
      '5 agents',
      'Unlimited policies',
      'Approval queues and roles',
      'Priority support',
      '1-year audit history',
    ],
    cta: 'Start with a demo',
    featured: true,
  },
  {
    name: 'Enterprise',
    price: 'Custom',
    period: 'annual or invoiced',
    description: 'For regulated teams with custom controls.',
    features: [
      'Unlimited calls',
      'Unlimited agents',
      'SSO and role-based access',
      'Custom retention and residency',
      'Dedicated support and onboarding',
      'Security review support',
    ],
    cta: 'Talk to sales',
    featured: false,
  },
];

const FAQ = [
  {
    q: 'What counts as a call?',
    a: 'A call is a completed inbound or outbound conversation handled by an agent. Failed connection attempts are not billed.',
  },
  {
    q: 'What happens if we exceed the plan?',
    a: 'Starter overage is $0.15 per call and Professional overage is $0.10 per call. We notify you before the limit is reached.',
  },
  {
    q: 'Can we bring our own phone numbers?',
    a: 'Yes. Callbird connects to SIP trunks and supported telephony providers, including ZIWO.',
  },
  {
    q: 'Is there a free trial?',
    a: 'We run a guided pilot rather than an unattended trial, so your policies and integrations are configured correctly from day one.',
  },
];

export default function PricingPage() {
  return (
    <PageShell
      eyebrow="Predictable Pricing"
      title="Start small. Keep the controls."
      lede="Every plan includes the policy engine, approval queue, and audit trail. You are never charged for a call the system blocks."
    >
      <div className="grid gap-6 lg:grid-cols-3">
        {PLANS.map((plan) => (
          <section
            key={plan.name}
            className={`flex flex-col rounded-2xl border p-8 bg-white shadow-sm transition-all ${
              plan.featured ? 'border-[#2b8a7e] ring-2 ring-[#2b8a7e]/20' : 'border-gray-200'
            }`}
          >
            <div className="flex items-center justify-between">
              <h2 className="font-display font-bold text-2xl text-[#0c3547]">{plan.name}</h2>
              {plan.featured && (
                <span className="rounded-full bg-[#e6f7f5] text-[#2b8a7e] px-3 py-1 font-mono text-xs font-semibold uppercase tracking-wider">
                  Most Popular
                </span>
              )}
            </div>
            <p className="mt-4">
              <span className="font-display font-bold text-4xl text-[#0c3547]">{plan.price}</span>
              <span className="ml-2 text-sm text-gray-500">{plan.period}</span>
            </p>
            <p className="mt-2 text-sm text-gray-600">{plan.description}</p>
            <ul className="mt-6 flex-1 space-y-3 text-sm text-gray-600">
              {plan.features.map((feature) => (
                <li key={feature} className="flex gap-2.5 items-center">
                  <span className="text-[#2b8a7e] font-bold" aria-hidden="true">✓</span>
                  {feature}
                </li>
              ))}
            </ul>
            <Link
              href={plan.name === 'Enterprise' ? '/contact?plan=enterprise' : `/contact?plan=${plan.name.toLowerCase()}`}
              className={`mt-8 rounded-full px-5 py-3 text-center text-sm font-semibold transition-all ${
                plan.featured
                  ? 'bg-[#0c3547] text-white hover:bg-[#071324] shadow-md'
                  : 'border border-gray-300 text-gray-800 hover:border-gray-500'
              }`}
            >
              {plan.cta}
            </Link>
          </section>
        ))}
      </div>

      <section className="mt-16 bg-white border border-gray-200 rounded-2xl p-8 shadow-sm">
        <h2 className="font-display font-bold text-2xl text-[#0c3547] mb-6">Frequently Asked Questions</h2>
        <div className="divide-y divide-gray-100">
          {FAQ.map((item) => (
            <details key={item.q} className="group py-4">
              <summary className="cursor-pointer list-none text-base font-semibold text-[#0c3547] marker:hidden flex items-center justify-between">
                <span>{item.q}</span>
                <span className="text-gray-400 group-open:rotate-180 transition-transform">▾</span>
              </summary>
              <p className="mt-2 max-w-3xl text-sm leading-relaxed text-gray-600">{item.a}</p>
            </details>
          ))}
        </div>
      </section>
    </PageShell>
  );
}
