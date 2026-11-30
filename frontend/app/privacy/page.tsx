import type { Metadata } from 'next';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

export const metadata: Metadata = {
  title: 'Privacy | Callbird',
  description: 'A plain-language summary of the data Callbird processes during a call.',
};

const SECTIONS = [
  {
    title: 'What we process',
    body: 'Call audio, transcripts, caller phone numbers, the intent and outcome of the call, and the policy decisions attached to it. We also process account and billing details for the workspace.',
  },
  {
    title: 'Why we process it',
    body: 'To run the call, enforce your policies, route approvals, produce the audit trail, and support your account. We do not sell call data or use your production calls to train shared models.',
  },
  {
    title: 'Who can see it',
    body: 'Access is limited to your workspace members and the operators you authorize. Callbird staff access is role-based, logged, and limited to support or security incidents.',
  },
  {
    title: 'How long we keep it',
    body: 'Retention is set per workspace. Starter keeps 30 days of audit history, Professional keeps one year, and Enterprise retention is contractual. Recordings follow the same schedule unless you choose a shorter one.',
  },
  {
    title: 'Your controls',
    body: 'You can export the audit trail, delete a call record, restrict recording, and choose the region where data is stored. Deleting a workspace removes its call data within the contracted window.',
  },
  {
    title: 'Subprocessors',
    body: 'We use speech synthesis, telephony, and cloud infrastructure providers to deliver the service. The current list and the data processing agreement are available on request.',
  },
];

export default function PrivacyPage() {
  return (
    <PageShell
      eyebrow="Data Privacy"
      title="A transparent summary of your call data."
      lede="This page explains our data model in plain language. It is a summary, not a replacement for the signed Data Processing Agreement (DPA)."
    >
      <div className="grid gap-6 md:grid-cols-2">
        {SECTIONS.map((section) => (
          <section key={section.title} className="rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
            <h2 className="font-display font-bold text-xl text-[#0c3547] mb-2">{section.title}</h2>
            <p className="text-sm leading-relaxed text-gray-600">{section.body}</p>
          </section>
        ))}
      </div>

      <div className="mt-12 rounded-2xl border border-gray-200 bg-white p-8 shadow-sm sm:flex sm:items-center sm:justify-between">
        <div>
          <h2 className="font-display font-bold text-2xl text-[#0c3547]">Need the paperwork?</h2>
          <p className="mt-1 text-sm text-gray-600">We can send the current DPA, subprocessor list, and tenant isolation architecture notes.</p>
        </div>
        <Link href="/contact?topic=privacy" className="mt-4 sm:mt-0 inline-block rounded-full bg-[#0c3547] text-white px-6 py-2.5 text-sm font-semibold hover:bg-[#071324] transition-colors">
          Contact privacy team →
        </Link>
      </div>
    </PageShell>
  );
}
