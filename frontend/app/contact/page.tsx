import type { Metadata } from 'next';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

export const metadata: Metadata = {
  title: 'Contact | Callbird',
  description: 'Book a guided demo or ask the Callbird team about security, pricing, or deployment.',
};

const TOPICS: Record<string, string> = {
  starter: 'Callbird Starter demo',
  professional: 'Callbird Professional demo',
  enterprise: 'Callbird Enterprise demo',
  security: 'Callbird security review',
  privacy: 'Callbird privacy request',
  demo: 'Callbird demo',
};

export default function ContactPage({
  searchParams,
}: {
  searchParams?: { plan?: string | string[]; topic?: string | string[] };
}) {
  const raw = searchParams?.plan ?? searchParams?.topic;
  const key = Array.isArray(raw) ? raw[0] : raw;
  const subject = TOPICS[key ?? 'demo'] ?? TOPICS.demo;
  const mailto = `mailto:sales@callbird.ai?subject=${encodeURIComponent(subject)}`;

  return (
    <PageShell
      eyebrow="Get in Touch"
      title="See Callbird on a real call."
      lede="A 30-minute demo runs a sample call, shows the policy decision, and walks through the approval and audit trail."
    >
      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
          <h2 className="font-display font-bold text-2xl text-[#0c3547]">Book a guided demo</h2>
          <p className="mt-2 text-sm leading-relaxed text-gray-600">
            Tell us your call volume, telephony setup, and the actions you want governed. We will tailor the sample
            call to your workflow and language requirements.
          </p>
          <a
            href={mailto}
            className="mt-6 inline-block rounded-full bg-[#0c3547] text-white px-6 py-2.5 text-sm font-semibold hover:bg-[#071324] transition-colors shadow-sm"
          >
            Email to book a time →
          </a>
          <p className="mt-3 text-xs text-gray-400">
            Subject: &ldquo;{subject}&rdquo;
          </p>
        </section>

        <section className="rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
          <h2 className="font-display font-bold text-2xl text-[#0c3547]">Prefer to look around first?</h2>
          <p className="mt-2 text-sm leading-relaxed text-gray-600">
            The interactive console runs a complete sample call with sample data. It is clearly labeled as a demo and does not
            place a real call without your permission.
          </p>
          <Link
            href="/console"
            className="mt-6 inline-block rounded-full border border-gray-300 text-gray-700 px-6 py-2.5 text-sm font-semibold hover:border-gray-500 transition-colors"
          >
            Open sample console →
          </Link>
        </section>
      </div>
    </PageShell>
  );
}
