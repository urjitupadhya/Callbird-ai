// Design tokens and constants

export const COLORS = {
  // Midnight Obsidian
  dark: {
    bgStart: '#05070D',
    bgEnd: '#0B1020',
    surface: '#111827',
    primary: '#2DD4BF',
    accent: '#FBBF24',
    danger: '#F43F5E',
    safe: '#4ADE80',
    textPrimary: '#E6EAF2',
    textMuted: '#94A3B8',
  },
  // Nature Light
  light: {
    bgStart: '#F5F7F2',
    bgEnd: '#FFFFFF',
    surface: '#FFFFFF',
    primary: '#0F766E',
    accent: '#B45309',
    danger: '#DC2626',
    safe: '#16A34A',
    textPrimary: '#0F172A',
    textMuted: '#64748B',
  },
};

export const VOICES = [
  'Rachel',
  'Adam',
  'Antoni',
  'Bella',
  'Dom',
  'Elli',
  'Josh',
  'Serena',
  'Sam',
  'Nicole',
];

export const NODES = [
  { id: 'triage', label: 'Triage', color: COLORS.dark.primary },
  { id: 'gather', label: 'Gather', color: COLORS.dark.primary },
  { id: 'decide', label: 'Decide', color: COLORS.dark.primary },
  { id: 'policy_check', label: 'Policy Check', color: COLORS.dark.accent },
  { id: 'approval', label: 'Approval', color: COLORS.dark.accent },
  { id: 'act', label: 'Act', color: COLORS.dark.safe },
  { id: 'reply', label: 'Reply', color: COLORS.dark.primary },
];

export const AUTONOMY_LADDER = [
  { level: 'A0', label: 'Read-Only', description: 'FAQs, specs, warranty lookup', autonomous: true },
  { level: 'A1', label: 'Low Risk', description: 'Simple updates', autonomous: true },
  { level: 'A2', label: 'Consequential', description: 'Reschedules, refunds', autonomous: false },
  { level: 'A3', label: 'High Impact', description: 'Financial, legal', autonomous: false },
];

export const PROOF_NUMBERS = {
  passRate: 100,
  scenarios: 37,
  workflowRuns: 111,
  violations: 0,
  tests: 65,
};

// Orb states per scene
export const ORB_STATES = {
  1: { type: 'idle', color: COLORS.dark.primary },
  2: { type: 'split', color: COLORS.dark.primary },
  3: { type: 'ribbon', color: COLORS.dark.primary },
  4: { type: 'fractured', color: COLORS.dark.danger },
  5: { type: 'fractured', color: COLORS.dark.danger },
  6: { type: 'shrunk', color: COLORS.dark.danger },
  7: { type: 'reform', color: COLORS.dark.primary },
  8: { type: 'split-minds', color: COLORS.dark.primary },
  9: { type: 'hovering', color: COLORS.dark.primary },
  10: { type: 'waveform', color: COLORS.dark.primary },
  11: { type: 'traveling', color: COLORS.dark.primary },
  12: { type: 'traveling', color: COLORS.dark.accent },
  13: { type: 'climbing', color: COLORS.dark.primary },
  14: { type: 'flashing', color: COLORS.dark.accent },
  15: { type: 'stamp', color: COLORS.dark.primary },
  16: { type: 'pulsing', color: COLORS.dark.primary },
  17: { type: 'light', color: COLORS.dark.primary },
  18: { type: 'satellites', color: COLORS.dark.primary },
  19: { type: 'constellation', color: COLORS.dark.primary },
  20: { type: 'bird', color: COLORS.dark.primary },
};

export const SCENE_HEIGHTS: Record<string | number, string> = {
  1: '100vh',
  2: '150vh',
  3: '120vh',
  4: '300vh', // pinned
  5: '250vh', // pinned
  6: '400vh', // pinned zoom
  7: '250vh', // pinned
  8: '200vh',
  9: '180vh',
  10: '220vh', // pinned
  11: '400vh', // pinned track
  12: '400vh', // pinned track
  13: '250vh', // pinned ladder
  14: '320vh', // pinned demos
  15: '300vh', // pinned chain
  16: '250vh', // pinned
  17: '450vh', // pinned recursive zoom
  18: '200vh',
  19: '350vh', // pinned montage
  20: '150vh',
  scene01: '100vh',
  scene02: '150vh',
  scene03: '120vh',
  scene04: '300vh',
  scene05: '250vh',
  scene06: '400vh',
  scene07: '250vh',
  scene08: '200vh',
  scene09: '180vh',
  scene10: '220vh',
  scene11: '400vh',
  scene12: '400vh',
  scene13: '250vh',
  scene14: '320vh',
  scene15: '300vh',
  scene16: '250vh',
  scene17: '450vh',
  scene18: '200vh',
  scene19: '350vh',
  scene20: '150vh',
};
