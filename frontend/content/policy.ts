/**
 * Single source of truth for configurable policy rules
 * Referenced by scenes 13 and 14
 */

export type RefundRuleType = 
  | 'UNDER_250_AUTO__OVER_250_HUMAN_APPROVAL'
  | 'OVER_250_BLOCKED_AND_ESCALATED';

export const REFUND_RULE: RefundRuleType = 'UNDER_250_AUTO__OVER_250_HUMAN_APPROVAL';

export const REFUND_THRESHOLDS = {
  UNDER_250_AUTO__OVER_250_HUMAN_APPROVAL: {
    autoLimit: 250,
    requiresApprovalAbove: 250,
    description: 'Refunds under $250 are allowed automatically. Refunds over $250 require human approval.',
    a0Description: 'Read-only: FAQs, specs, warranty lookup',
    a1Description: 'Low-stakes: simple confirmations under $250',
    a2Description: 'Consequential: reschedules and over-limit refunds require human sign-off',
    a3Description: 'Reserved: future expansion',
  },
  OVER_250_BLOCKED_AND_ESCALATED: {
    autoLimit: 250,
    requiresApprovalAbove: null,
    description: 'Refunds over $250 are blocked and escalated to a supervisor.',
    a0Description: 'Read-only: FAQs, specs, warranty lookup',
    a1Description: 'Low-stakes: simple confirmations under $250',
    a2Description: 'Blocked: over-limit refunds escalate to supervisor',
    a3Description: 'Reserved: future expansion',
  },
} as const;

export const getCurrentRefundPolicy = () => REFUND_THRESHOLDS[REFUND_RULE];

export const PROOF_NUMBERS = {
  scenariosTotal: 37,
  workflowRuns: 111,
  policyViolations: 0,
  testsTotal: 74,
  testsPassing: 74,
  passRate: 100,
  label: 'Internal evaluation benchmark',
} as const;

export const VOICES = [
  'Rachel', 'Adam', 'Antoni', 'Bella', 'Dom',
  'Elli', 'Josh', 'Serena', 'Sam', 'Nicole'
] as const;

export const VOICE_SLIDERS = [
  'Stability',
  'Similarity Boost',
  'Style Exaggeration',
  'Speed'
] as const;

export const NODE_NAMES = [
  'triage',
  'gather',
  'decide',
  'policy_check',
  'approval',
  'act',
  'reply'
] as const;

export const NODE_DESCRIPTIONS = {
  triage: 'Quarantines untrusted input, classifies intent, detects language (English, German, Hindi/Hinglish), blocks injection',
  gather: 'Read-only reads from the authoritative CRM and knowledge base',
  decide: 'Proposes a typed action (ProposedAction); has no write power',
  policy_check: 'Deterministic Python outside the LLM; returns ALLOW, REQUIRE_APPROVAL or DENY',
  approval: 'Pauses for a human supervisor when required',
  act: 'The only node that writes; idempotent; commits an audit event',
  reply: 'Speaks a truthful answer with enforced citations',
} as const;
