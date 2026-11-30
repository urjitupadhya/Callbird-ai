import type { Metadata } from 'next';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

export const metadata: Metadata = {
  title: 'Security | Callbird',
  description: 'How Callbird separates model output from authority, and how we handle call data.',
};

const CONTROLS = [
  {
    title: 'Policy outside the model',
    body: 'The model can propose an action but cannot execute one. Policy is evaluated in deterministic code, versioned, and attached to every decision.',
  },
  {
    title: 'Human approval by default',
    body: 'Actions above your limits wait for a named operator. Each request shows the caller context, the reason, the proposed change, and the expiry.',
  },
  {
    title: 'Single-use, auditable actions',
    body: 'An approval is bound to the exact proposal and consumed once. Every decision writes an event to the audit trail with the policy version.',
  },
  {
    title: 'Least-privilege access',
    body: 'Operators, administrators, and integrations have separate roles. Production admin access is server-side and is not granted by a browser toggle.',
  },
  {
    title: 'Call data handling',
    body: 'Recordings, transcripts, and caller identifiers are tenant-scoped. Retention is configurable, and production data is not used to train shared models.',
  },
  {
    title: 'Deployment choices',
    body: 'Callbird runs as a managed service or inside your cloud account. Telephony can stay on your existing SIP or ZIWO infrastructure.',
  },
];

export default function SecurityPage() {
  return (
    <PageShell
      eyebrow="Zero-Trust Security"
      title="The model talks. The policy decides."
      lede="Most voice agents put policy in a prompt and hope. Callbird moves authority into code you can review, version, and audit."
    >
      <div className="grid gap-6 md:grid-cols-2">
        {CONTROLS.map((control) => (
          <section key={control.title} className="rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
            <h2 className="font-display font-bold text-xl text-[#0c3547] mb-2">{control.title}</h2>
            <p className="text-sm leading-relaxed text-gray-600">{control.body}</p>
          </section>
        ))}
      </div>

      <section className="mt-14 rounded-2xl border border-gray-200 bg-white p-8 shadow-sm">
        <h2 className="font-display font-bold text-2xl text-[#0c3547]">Enterprise Evaluation & Compliance</h2>
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-gray-600">
          We provide enterprise security review packs, architecture whitepapers, threat models, and Data Processing Agreements (DPA). Callbird supports self-hosted or dedicated single-tenant VPC deployments with zero third-party telemetry sharing.
        </p>
        <div className="mt-6 flex flex-wrap gap-4">
          <Link href="/contact?topic=security" className="rounded-full bg-[#0c3547] text-white px-6 py-2.5 text-sm font-semibold hover:bg-[#071324] transition-colors">
            Request security pack
          </Link>
          <Link href="/product" className="rounded-full border border-gray-300 text-gray-700 px-6 py-2.5 text-sm font-medium hover:border-gray-500 transition-colors">
            Review architecture
          </Link>
        </div>
      </section>
    </PageShell>
  );
}
