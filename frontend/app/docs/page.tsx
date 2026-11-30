import type { Metadata } from 'next';
import Link from 'next/link';
import { PageShell } from '@/components/marketing/SiteChrome';

export const metadata: Metadata = {
  title: 'Documentation & API Reference | Callbird AI',
  description: 'Complete technical reference, LangGraph pipeline documentation, and REST endpoints for Callbird AI.',
};

const SECTIONS = [
  {
    id: 'architecture',
    title: '1. Architecture & The 7-Node LangGraph Pipeline',
    content: `
Callbird AI processes every call turn through a strict, deterministic 7-node state machine:
1. **Triage Node**: Detects caller intent, urgency SLA (P1_CRITICAL to P4_LOW), and locks language context.
2. **Gather Node**: Fetches authoritative read-only records from BMW ConnectedDrive CRM and verified Knowledge Base articles.
3. **Decide Node**: Synthesizes a structured ProposedAction with estimated dollar amount, blast radius, and rationale.
4. **Policy Check Node**: Evaluates compiled Python AST rules outside the LLM prompt. Financial caps ($250 threshold) and safety invariants are checked.
5. **Approval Node**: If risk threshold is exceeded, pauses execution and routes approval card to human operator desk.
6. **Act Node**: Executes the idempotent state mutation with before-and-after cryptographic fingerprint hashing.
7. **Reply Node**: Returns customer-facing reply with mandatory source citation tags (e.g. [source_id: KB-BMW-TIRE-001]).
    `,
  },
  {
    id: 'telephony',
    title: '2. Telephony & WebSocket Audio Streaming',
    content: `
- **Protocol**: Bidirectional raw PCM audio (16kHz 16-bit mono) streamed over WebSockets (\`/ws/voice/{call_id}\`).
- **SIP Carriers**: Multi-carrier trunking with ZIWO primary, Twilio and Telnyx automatic fallback.
- **NAT Traversal**: Dynamic STUN/TURN credential issuance via \`/api/v1/telephony/turn-credentials\`.
- **Latency Target**: p95 pipeline round-trip < 2,000ms (achieved 22ms in deterministic benchmarks).
    `,
  },
  {
    id: 'api',
    title: '3. Core REST API Endpoints',
    content: `
- **POST /api/v1/tickets**: Submit customer utterance for governed LangGraph execution.
- **GET /api/v1/approvals**: List pending operator authorizations.
- **POST /api/v1/approvals/{id}/decide**: Operator sign-off or rejection (commits to synthetic state & audit ledger).
- **POST /api/v1/voice/synthesize**: Synthesize speech using Sarvam Bulbul v3, ElevenLabs, or Cartesia.
- **GET /api/v1/audit/events**: Query append-only Merkle audit chain with cryptographic proofs.
- **POST /api/v1/kill-switch**: Platform-wide emergency halt (blocks all automated actions instantly).
    `,
  },
  {
    id: 'bmw',
    title: '4. BMW ConnectedDrive Knowledge Base & Telemetry',
    content: `
- **KB-BMW-TIRE-001**: Model tire specifications (3 Series G20: 36 PSI front, 38 PSI rear; M3: 36/40 PSI; X5: 35/38 PSI).
- **KB-BMW-WARRANTY-002**: 4-year / 50,000-mile factory warranty + 3-year complimentary BMW Ultimate Care.
- **KB-BMW-APPT-003**: 24-hour advance free appointment rescheduling policy.
- **KB-BMW-RECALL-004**: Active safety recall notices (airbag inflator R2024-BMW-003, iDrive 8 software update).
- **KB-BMW-ROADSIDE-005**: 24/7 emergency dispatch (1-800-332-4269).
    `,
  },
];

export default function DocsPage() {
  return (
    <PageShell
      eyebrow="Developer Docs"
      title="Platform Documentation &amp; API Reference"
      lede="Everything you need to integrate, govern, and deploy autonomous automotive telephony agents with zero prompt vulnerability."
    >
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* Sidebar Nav */}
        <div className="lg:col-span-1">
          <div className="bg-white p-5 rounded-2xl border border-gray-200 sticky top-24 shadow-sm">
            <h4 className="text-xs font-bold uppercase tracking-wider text-gray-500 mb-3">
              Table of Contents
            </h4>
            <ul className="space-y-2 text-sm">
              {SECTIONS.map((s) => (
                <li key={s.id}>
                  <a href={`#${s.id}`} className="text-gray-600 hover:text-[#00a3e0] transition-colors block">
                    {s.title.split('.')[1] || s.title}
                  </a>
                </li>
              ))}
            </ul>
            <div className="mt-6 pt-4 border-t border-gray-100">
              <Link
                href="/console"
                className="text-xs font-bold text-[#0c3547] hover:text-[#00a3e0] flex items-center gap-1"
              >
                Open Live Console →
              </Link>
            </div>
          </div>
        </div>

        {/* Content Area */}
        <div className="lg:col-span-3 space-y-8">
          {SECTIONS.map((s) => (
            <section
              key={s.id}
              id={s.id}
              className="bg-white p-6 sm:p-8 rounded-2xl border border-gray-200 shadow-sm scroll-mt-28"
            >
              <h2 className="text-xl sm:text-2xl font-bold text-[#0c3547] mb-4 font-display">
                {s.title}
              </h2>
              <div className="text-sm sm:text-base text-gray-700 leading-relaxed whitespace-pre-line font-sans">
                {s.content.trim()}
              </div>
            </section>
          ))}

          {/* Quick API Explorer Banner */}
          <div className="bg-[#0c3547] text-white p-6 sm:p-8 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-4">
            <div>
              <h3 className="font-bold text-lg mb-1">Interactive OpenAPI Swagger UI</h3>
              <p className="text-xs sm:text-sm text-gray-300">
                Explore every endpoint with live payload execution on the local gateway.
              </p>
            </div>
            <a
              href="http://localhost:8000/docs"
              target="_blank"
              rel="noopener noreferrer"
              className="px-5 py-2.5 bg-[#4fd1c5] text-[#0c3547] rounded-lg font-semibold text-xs sm:text-sm hover:bg-[#38b2ac] transition-colors shrink-0"
            >
              Open Swagger Docs →
            </a>
          </div>
        </div>
      </div>
    </PageShell>
  );
}

