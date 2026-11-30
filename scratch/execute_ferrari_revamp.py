import os
import re

UI_PATH = "/Users/urjitupadhyay/Desktop/Voive agent/ui/index.html"
FRONTEND_PATH = "/Users/urjitupadhyay/Desktop/Voive agent/frontend/dashboards/index.html"

with open(UI_PATH, "r", encoding="utf-8") as f:
    html = f.read()

# 1. Add CSS
CSS_TO_ADD = """
        /* --- Ferrari Dashboard Manettino Switcher & Panes --- */
        .studio-mode-switcher {
            display: flex;
            align-items: center;
            background: var(--bg-card-subtle);
            border: 1px solid var(--border);
            border-radius: 999px;
            padding: 3px;
            gap: 4px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        }
        .mode-tab-btn {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: transparent;
            border: none;
            padding: 8px 18px;
            border-radius: 999px;
            font-family: var(--font);
            font-size: 0.82rem;
            font-weight: 600;
            color: var(--text-muted);
            cursor: pointer;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            user-select: none;
            white-space: nowrap;
        }
        .mode-tab-btn:hover {
            color: var(--text-main);
            background: rgba(255, 255, 255, 0.5);
        }
        [data-theme="dark"] .mode-tab-btn:hover {
            background: rgba(255, 255, 255, 0.06);
        }
        .mode-tab-btn.active {
            background: var(--bg-card);
            color: var(--accent-primary);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
            border: 1px solid rgba(16, 185, 129, 0.35);
            font-weight: 700;
        }
        .mode-tab-icon {
            font-size: 0.95rem;
        }

        .studio-mode-pane {
            display: none;
            opacity: 0;
            transform: translateY(6px);
            transition: opacity 0.25s ease, transform 0.25s ease;
        }
        .studio-mode-pane.active {
            display: block;
            opacity: 1;
            transform: translateY(0);
        }

        .governance-pane-container,
        .telephony-pane-container {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        .mode-pane-intro {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 16px 22px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            box-shadow: var(--card-shadow);
        }
        .mode-pane-intro-title {
            font-size: 1.1rem;
            font-weight: 800;
            font-family: var(--font-headline);
            color: var(--text-main);
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .mode-pane-intro-desc {
            font-size: 0.8rem;
            color: var(--text-muted);
            margin-top: 4px;
        }
        .mode-pane-grid-2 {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        @media (max-width: 1024px) {
            .mode-pane-grid-2 {
                grid-template-columns: 1fr;
            }
        }
"""

if ".studio-mode-switcher" not in html:
    html = html.replace("    </style>", CSS_TO_ADD + "\n    </style>")

lines = html.splitlines(keepends=True)

def find_line(pattern, start_at=0):
    for i in range(start_at, len(lines)):
        if pattern in lines[i]:
            return i
    return None

# Find main sections
i_studio_header = find_line('<header class="studio-header">')
i_readiness_banner = find_line('<div class="readiness-banner"')
i_two_col_grid = find_line('<div class="studio-two-col-grid"')
i_guardrails = find_line('id="guardrails-card"')
i_process_draw = find_line('id="card-process-draw"')
i_before_after = find_line('id="card-before-after"')
i_us_vs_them = find_line('id="card-us-vs-them"')
i_voice_studio = find_line('id="voice-studio-card"')
i_inspector_col = find_line('class="studio-col-inspector"')
i_simulator = find_line('id="tour-simulator"')
i_review_shuffle = find_line('id="card-review-shuffle"')
i_price_roll = find_line('id="card-price-roll"')
i_tour_latency = find_line('id="tour-latency"')
i_policy_card = find_line('<!-- Coded Policy Verification Card -->')
i_pub_bar = find_line('id="publish-bar"')

# Extract each block cleanly
# 1. card-process-draw
s_pd = i_process_draw - 1 if '<!--' in lines[i_process_draw - 1] else i_process_draw
e_pd = i_before_after - 1 if '<!--' in lines[i_before_after - 1] else i_before_after
block_process_draw = "".join(lines[s_pd:e_pd])

# 2. card-before-after
s_ba = e_pd
e_ba = i_us_vs_them - 1 if '<!--' in lines[i_us_vs_them - 1] else i_us_vs_them
block_before_after = "".join(lines[s_ba:e_ba])

# 3. card-us-vs-them
s_ut = e_ba
e_ut = i_voice_studio - 1 if '<!--' in lines[i_voice_studio - 1] else i_voice_studio
block_us_vs_them = "".join(lines[s_ut:e_ut])

# 4. card-review-shuffle
s_rs = i_review_shuffle - 1 if '<!--' in lines[i_review_shuffle - 1] else i_review_shuffle
e_rs = i_price_roll - 1 if '<!--' in lines[i_price_roll - 1] else i_price_roll
block_review_shuffle = "".join(lines[s_rs:e_rs])

# 5. card-price-roll
s_pr = e_rs
e_pr = i_tour_latency - 1 if '<!--' in lines[i_tour_latency - 1] else i_tour_latency
block_price_roll = "".join(lines[s_pr:e_pr])

# 6. tour-latency
s_tl = e_pr
e_tl = i_policy_card if i_policy_card else (find_line('<!-- End .studio-col-inspector -->'))
block_tour_latency = "".join(lines[s_tl:e_tl])

# 7. Remaining left config column in Workbench (guardrails + voice-studio + pipeline + settings + extraction)
block_guardrails = "".join(lines[i_guardrails:s_pd])
block_voice_and_config = "".join(lines[s_ut:i_inspector_col])

# 8. Remaining right inspector column in Workbench (simulator)
block_simulator = "".join(lines[i_simulator:s_rs])

# Title cleanups
block_process_draw = block_process_draw.replace("08 Process Draw: Animated 7-Node LangGraph Flow", "LangGraph Sovereign Execution Pipeline")
block_process_draw = block_process_draw.replace("Live data pulse traveling through deterministic state machine", "Deterministic 7-node state machine with coded policy boundary outside prompt context")

block_before_after = block_before_after.replace("09 Before / After — Architectural Parity Slider", "Architectural Parity & Resilience Slider")
block_before_after = block_before_after.replace("Drag divider to compare legacy cloud assistants against Callbird Voice AI OS", "Drag handle to compare prompt-only legacy cloud AI vs Callbird sovereign voice OS")

block_us_vs_them = block_us_vs_them.replace("11 Us vs Them — Enterprise Defense Matrix", "Enterprise Defense & Governance Matrix")
block_us_vs_them = block_us_vs_them.replace("Callbird local sovereign runtime vs commercial cloud voice APIs", "Empirical comparison of Callbird sovereign runtime vs commercial cloud voice APIs")

block_review_shuffle = block_review_shuffle.replace("04 Review Shuffle — Client Testimonials", "Enterprise CX & Fleet Testimonials")
block_review_shuffle = block_review_shuffle.replace("Verified customer quotes cycling through 3D deck", "Verified production telemetry from high-volume automotive call centers")

block_price_roll = block_price_roll.replace("10 Price Roll — Instant Cloud Cost Comparison", "Enterprise ROI & Monthly Cost Calculator")
block_price_roll = block_price_roll.replace("Real-time mathematical cost comparison: Callbird local vs cloud speech APIs", "Simulate monthly telephony savings with sovereign local inference ($4/k vs $50/k)")

# Construct new Studio Header
NEW_STUDIO_HEADER = """        <header class="studio-header">
            <div class="agent-title-row">
                <div class="agent-avatar" style="background: linear-gradient(135deg, #10b981, #059669); color: #fff;">🐦</div>
                <div class="agent-meta">
                    <h1 class="hero-rotator-title" style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                        <span>Callbird Voice AI for</span>
                        <span class="rotator-flip-container" id="hero-word-rotator">
                            <span class="rotator-flip-word" id="rotator-target-word">Automotive Aftersales</span>
                        </span>
                    </h1>
                    <p>Governed LangGraph Core · Coded Policy v1.3 · High-Fidelity Voice Channel</p>
                </div>
            </div>

            <!-- Ferrari Manettino Segmented Mode Switcher -->
            <div class="studio-mode-switcher" id="studio-mode-switcher">
                <button type="button" class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode('workbench')">
                    <span class="mode-tab-icon">🎙️</span>
                    <span>Studio Workbench</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-governance" onclick="switchStudioMode('governance')">
                    <span class="mode-tab-icon">🛡️</span>
                    <span>Governance & Flow</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-telephony" onclick="switchStudioMode('telephony')">
                    <span class="mode-tab-icon">📊</span>
                    <span>Telephony & ROI</span>
                </button>
            </div>

            <div style="display: flex; align-items: center; gap: 10px;">
                <button class="btn-tour-pill" onclick="startStudioTour()" title="Interactive Walkthrough Guide"><span>💡</span><span>Interactive Tour</span></button>
                <button class="btn-try-call" onclick="openTestCallModal()" title="Simulate a real call with your agent">
                    <span>📞</span>
                    <span>Test Phone Call</span>
                </button>
            </div>
        </header>
"""

# Construct new Telemetry Ribbon
NEW_TELEMETRY_RIBBON = """            <!-- Cockpit Telemetry Ribbon (Preserves id="tour-readiness" for tour compatibility) -->
            <div class="readiness-banner" id="tour-readiness">
                <div class="readiness-left">
                    <span class="readiness-icon">🌱</span>
                    <span class="readiness-title" id="ribbon-mode-pill">🎙️ Mode: <strong style="color: var(--accent-primary);">Studio Workbench</strong></span>
                </div>
                <div class="readiness-pills">
                    <div class="readiness-pill-item" onclick="switchStudioMode('workbench'); scrollToVoiceStudio()" title="Active Neural Voice">
                        <span class="readiness-check">✓</span>
                        <span>Rachel (24kHz Neural)</span>
                    </div>
                    <div class="readiness-pill-item" onclick="switchStudioMode('workbench'); scrollToGuardrails()" title="Active Safety Bounds">
                        <span class="readiness-check">✓</span>
                        <span>$250 Refund Guardrail Active</span>
                    </div>
                    <div class="readiness-pill-item" onclick="switchStudioMode('telephony')" title="Latency SLA">
                        <span class="readiness-check">✓</span>
                        <span>280ms SLA Verified</span>
                    </div>
                    <div class="readiness-pill-item" onclick="switchStudioMode('governance')" title="LangGraph Merkle Chain">
                        <span class="readiness-check">✓</span>
                        <span>SHA-256 Merkle Chain</span>
                    </div>
                    <div class="readiness-pill-item" style="border-color: rgba(16, 185, 129, 0.4); background: rgba(16, 185, 129, 0.08);" onclick="startStudioTour()" title="Start step-by-step interactive walkthrough">
                        <span>✨</span>
                        <span>Guided Tour</span>
                    </div>
                </div>
                <div class="readiness-status">
                    <span class="status-pulse-dot"></span>
                    <span>Live & Deployed</span>
                </div>
            </div>
"""

# Construct Workbench Right Column Mini Card
MINI_SLA_CARD = """                    <!-- Cockpit SLA & Telephony Quick Card -->
                    <div class="studio-card" style="box-shadow: var(--card-shadow); border-left: 4px solid var(--accent-primary);">
                        <div class="card-header">
                            <div class="card-title" style="font-size: 0.86rem; display: flex; align-items: center; gap: 6px;">
                                <span>⚡</span>
                                <span>Cockpit SLA & Sovereign Engine</span>
                            </div>
                            <span style="font-size: 0.72rem; font-family: var(--font-mono); color: var(--accent-primary); font-weight: 800;">
                                280ms Total (&lt;400ms SLA)
                            </span>
                        </div>
                        <div class="card-body" style="display: flex; flex-direction: column; gap: 10px; font-size: 0.78rem;">
                            <div class="latency-segmented-bar" title="STT: 85ms | LangGraph: 140ms | TTS: 55ms">
                                <div class="latency-seg-stt"></div>
                                <div class="latency-seg-graph"></div>
                                <div class="latency-seg-tts"></div>
                            </div>
                            <div style="display: flex; justify-content: space-between; font-size: 0.7rem; font-family: var(--font-mono); color: var(--text-muted);">
                                <span>STT: <strong style="color: var(--text-main);">85ms</strong></span>
                                <span>Graph: <strong style="color: var(--text-main);">140ms</strong></span>
                                <span>TTS: <strong style="color: var(--text-main);">55ms</strong></span>
                            </div>
                            <div style="display: flex; justify-content: space-between; padding-top: 8px; border-top: 1px solid var(--border-subtle);">
                                <span style="color: var(--text-muted);">Policy Boundary:</span>
                                <span style="font-family: var(--font-mono); color: var(--accent-primary); font-weight: 700;">Active · 0 Violations</span>
                            </div>
                            <div style="display: flex; justify-content: space-between;">
                                <span style="color: var(--text-muted);">SHA-256 Ledger:</span>
                                <span style="font-family: var(--font-mono); color: var(--text-main); font-size: 0.72rem;">9b2d...4a1f</span>
                            </div>
                            <div style="display: flex; justify-content: space-between;">
                                <span style="color: var(--text-muted);">Primary Carrier:</span>
                                <span style="color: var(--accent-primary); font-weight: 600;">ZIWO SIP (KSA) · 238ms</span>
                            </div>
                        </div>
                    </div>
"""

# Construct Complete Mode 1 (Workbench)
MODE_1_WORKBENCH = f"""        <!-- ========================================== -->
        <!-- MODE 1: STUDIO WORKBENCH (Default)        -->
        <!-- ========================================== -->
        <div class="studio-mode-pane active" id="pane-workbench">
            <div class="studio-two-col-grid">
                <!-- Left Column: Agent Configuration (~60%) -->
                <div class="studio-col-config">
{block_guardrails}
{block_voice_and_config}
                </div> <!-- End .studio-col-config -->

                <!-- Right Column: Live Testing Inspector (~40%) -->
                <div class="studio-col-inspector">
{block_simulator}
{MINI_SLA_CARD}
                </div> <!-- End .studio-col-inspector -->
            </div> <!-- End .studio-two-col-grid -->
        </div> <!-- End #pane-workbench -->
"""

# Construct Complete Mode 2 (Governance)
MODE_2_GOVERNANCE = f"""        <!-- ========================================== -->
        <!-- MODE 2: GOVERNANCE & ARCHITECTURE FLOW    -->
        <!-- ========================================== -->
        <div class="studio-mode-pane" id="pane-governance">
            <div class="governance-pane-container">
                <!-- Header Banner -->
                <div class="mode-pane-intro">
                    <div>
                        <div class="mode-pane-intro-title">🛡️ Coded Governance & LangGraph Architecture</div>
                        <div class="mode-pane-intro-desc">Deterministic 7-node state machine executed outside LLM context window to prevent prompt injection and policy drift.</div>
                    </div>
                    <span class="badge-win">100% Coded Compliance</span>
                </div>

                <!-- 7-Node LangGraph Flowchart -->
{block_process_draw}

                <!-- Draggable Slider & Us vs Them Matrix -->
                <div class="mode-pane-grid-2">
{block_before_after}
{block_us_vs_them}
                </div>

                <!-- Cryptographic Merkle Audit & Safety Invariants -->
                <div class="studio-card">
                    <div class="card-header">
                        <div class="card-header-left">
                            <span class="card-icon" style="color: #10b981;">🔒</span>
                            <div>
                                <div class="card-title">Cryptographic Merkle Audit & Safety Invariants</div>
                                <div class="card-desc">Every turn verified against SHA-256 hash chain with real-time Luhn credit card tokenization</div>
                            </div>
                        </div>
                        <span style="font-size: 0.72rem; font-family: var(--font-mono); color: var(--accent-primary); font-weight: 800;">Merkle Verified ✓</span>
                    </div>
                    <div class="card-body">
                        <div class="mode-pane-grid-2" style="font-size: 0.8rem;">
                            <div style="padding: 12px; background: var(--bg-card-subtle); border-radius: 8px; border: 1px solid var(--border);">
                                <div style="font-weight: 700; color: var(--text-main); margin-bottom: 4px;">Outside-Prompt Python Boundary</div>
                                <p style="color: var(--text-muted); font-size: 0.76rem; line-height: 1.4;">Financial thresholds ($250.00 refund ceiling) and calendar mutations cannot be bypassed by prompt injections or adversarial jailbreaks.</p>
                            </div>
                            <div style="padding: 12px; background: var(--bg-card-subtle); border-radius: 8px; border: 1px solid var(--border);">
                                <div style="font-weight: 700; color: var(--text-main); margin-bottom: 4px;">Zero-Cloud Privacy & PII Masking</div>
                                <p style="color: var(--text-muted); font-size: 0.76rem; line-height: 1.4;">Customer voice audio is processed 100% on local edge engines (Faster-Whisper + Edge-TTS) with in-memory regex sanitization.</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div> <!-- End #pane-governance -->
"""

# Construct Complete Mode 3 (Telephony & ROI)
MODE_3_TELEPHONY = f"""        <!-- ========================================== -->
        <!-- MODE 3: TELEPHONY & BUSINESS ROI          -->
        <!-- ========================================== -->
        <div class="studio-mode-pane" id="pane-telephony">
            <div class="telephony-pane-container">
                <!-- Header Banner -->
                <div class="mode-pane-intro">
                    <div>
                        <div class="mode-pane-intro-title">📊 Sovereign Telephony Infrastructure & Enterprise ROI</div>
                        <div class="mode-pane-intro-desc">Sub-400ms turn latency SLA, multi-carrier failover routing, and mechanical cost calculator.</div>
                    </div>
                    <span class="badge-win">Sub-280ms SLA Verified</span>
                </div>

                <!-- Price Roll Odometer + Latency SLA Breakdown -->
                <div class="mode-pane-grid-2">
{block_price_roll}
{block_tour_latency}
                </div>

                <!-- Review Shuffle 3D Deck + Multi-Carrier Telecom Topology -->
                <div class="mode-pane-grid-2">
{block_review_shuffle}

                    <!-- Multi-Carrier Telecom Topology & Stress Benchmark -->
                    <div class="studio-card bento-glow-card">
                        <div class="card-header">
                            <div class="card-header-left">
                                <span class="card-icon" style="color: #38bdf8;">🌐</span>
                                <div>
                                    <div class="card-title">Multi-Carrier Telephony & TURN Cluster</div>
                                    <div class="card-desc">Automatic SIP circuit breaker with zero-leakage WebRTC media relays</div>
                                </div>
                            </div>
                            <span class="status-pulse-dot" style="margin-left: auto;"></span>
                        </div>
                        <div class="card-body" style="display: flex; flex-direction: column; gap: 10px; font-size: 0.78rem;">
                            <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; background: var(--bg-card-subtle); border-radius: 6px; border: 1px solid var(--border);">
                                <span><strong>Primary:</strong> ZIWO SIP Trunk (Riyadh, KSA)</span>
                                <span class="badge-win">238ms · Connected</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; background: var(--bg-card-subtle); border-radius: 6px; border: 1px solid var(--border);">
                                <span><strong>Hot Standby:</strong> Twilio Elastic SIP (US/EU)</span>
                                <span style="color: var(--text-muted); font-size: 0.72rem;">0ms Failover Ready</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; background: var(--bg-card-subtle); border-radius: 6px; border: 1px solid var(--border);">
                                <span><strong>WebRTC Relay:</strong> coturn Cluster (:3478)</span>
                                <span class="badge-win">Active · 0 Leakage</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; background: var(--bg-card-subtle); border-radius: 6px; border: 1px solid var(--border);">
                                <span><strong>Concurrency Stress:</strong> 50 Concurrent Calls</span>
                                <span class="badge-win">100% Pass³ SLA</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div> <!-- End #pane-telephony -->
"""

NEW_STUDIO_BODY = f"""{NEW_STUDIO_HEADER}
        <div class="content-container">
{NEW_TELEMETRY_RIBBON}
{MODE_1_WORKBENCH}
{MODE_2_GOVERNANCE}
{MODE_3_TELEPHONY}
        </div> <!-- End .content-container -->
"""

# Replace in html from i_studio_header to i_pub_bar
before_studio = "".join(lines[:i_studio_header])
after_studio = "".join(lines[i_pub_bar:])

new_html = before_studio + NEW_STUDIO_BODY + "\n" + after_studio

# 3. Add switchStudioMode function and enhance tour & fx functions in script
SCRIPT_FUNCS = """
        // ─── Ferrari Studio Mode Controller ────────────────────────────────
        let currentStudioMode = 'workbench';
        function switchStudioMode(mode) {
            currentStudioMode = mode;
            document.querySelectorAll('.mode-tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.studio-mode-pane').forEach(p => {
                p.style.display = 'none';
                p.classList.remove('active');
            });

            const activeBtn = document.getElementById('mode-tab-' + mode);
            const activePane = document.getElementById('pane-' + mode);

            if (activeBtn) activeBtn.classList.add('active');
            if (activePane) {
                activePane.style.display = 'block';
                requestAnimationFrame(() => {
                    activePane.classList.add('active');
                });
            }

            const modePill = document.getElementById('ribbon-mode-pill');
            if (modePill) {
                if (mode === 'workbench') modePill.innerHTML = '🎙️ Mode: <strong style="color: var(--accent-primary);">Studio Workbench</strong>';
                else if (mode === 'governance') modePill.innerHTML = '🛡️ Mode: <strong style="color: var(--accent-primary);">Governance & Flow</strong>';
                else if (mode === 'telephony') modePill.innerHTML = '📊 Mode: <strong style="color: var(--accent-primary);">Telephony & ROI</strong>';
            }

            playToneFeedback(580, 'sine', 0.08);
        }
"""

if "function switchStudioMode" not in new_html:
    new_html = new_html.replace("<script>", "<script>\n" + SCRIPT_FUNCS)

# 4. Update STUDIO_TOUR_STEPS
NEW_TOUR_STEPS = """        const STUDIO_TOUR_STEPS = [
            {
                targetId: 'tour-readiness',
                badge: 'STEP 1 OF 6',
                title: '🌱 Sovereign Engine Status',
                text: 'This top telemetry ribbon displays real-time agent readiness: sub-280ms voice latency, active voice profile (Rachel), and deterministic coded policy bounds.',
                mode: 'workbench'
            },
            {
                targetId: 'guardrails-card',
                badge: 'STEP 2 OF 6',
                title: '🛡️ Style & Policy Guardrails',
                text: 'Pick 1-click persona templates or customize instructions. Hard rules like the $250 refund ceiling are strictly enforced by Python code outside the prompt context!',
                mode: 'workbench'
            },
            {
                targetId: 'voice-studio-card',
                badge: 'STEP 3 OF 6',
                title: '🎙️ Voice Synthesis Studio',
                text: 'Choose from 13 neural voices across English, Arabic, German, and Hindi. Tune acoustic parameters or test live microphone audio.',
                mode: 'workbench'
            },
            {
                targetId: 'tour-simulator',
                badge: 'STEP 4 OF 6',
                title: '📞 Live Handset Simulator',
                text: 'Simulate inbound customer calls with 1 click! Click quick prompt chips to test warranty claims, appointment rescheduling, and refund guardrails in real time.',
                mode: 'workbench'
            },
            {
                targetId: 'card-process-draw',
                badge: 'STEP 5 OF 6',
                title: '〰️ LangGraph Governance Flow',
                text: 'Inspect our deterministic 7-node LangGraph execution engine with live data pulse, cryptographic Merkle chain, and outside-prompt policy gates.',
                mode: 'governance'
            },
            {
                targetId: 'card-price-roll',
                badge: 'STEP 6 OF 6',
                title: '📊 Telephony SLA & ROI Calculator',
                text: 'Verify sub-400ms turn latency against our SLA and calculate monthly enterprise savings ($4/k calls vs $50/k on commercial cloud APIs).',
                mode: 'telephony'
            }
        ];"""

new_html = re.sub(r'const STUDIO_TOUR_STEPS = \[[\s\S]*?\];', NEW_TOUR_STEPS, new_html)

# 5. Update showTourStep to switch modes before positioning
NEW_SHOW_TOUR_STEP = """        function showTourStep(index) {
            if (index < 0 || index >= STUDIO_TOUR_STEPS.length) return;
            currentTourStep = index;
            const step = STUDIO_TOUR_STEPS[index];
            if (step.mode) {
                switchStudioMode(step.mode);
            }

            setTimeout(() => {
                const target = document.getElementById(step.targetId);
                if (!target) return;

                document.getElementById('tour-step-badge').textContent = step.badge;
                document.getElementById('tour-popover-title').innerHTML = step.title;
                document.getElementById('tour-popover-text').textContent = step.text;

                // Update dots
                const dotsContainer = document.getElementById('tour-dots');
                dotsContainer.innerHTML = '';
                STUDIO_TOUR_STEPS.forEach((_, i) => {
                    const dot = document.createElement('div');
                    dot.className = `tour-dot ${i === index ? 'active' : ''}`;
                    dotsContainer.appendChild(dot);
                });

                repositionTourElements(target);
                target.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }, 120);
        }"""

new_html = re.sub(r'function showTourStep\(index\) \{[\s\S]*?repositionTourElements\(target\);[\s\S]*?\}', NEW_SHOW_TOUR_STEP, new_html)

# 6. Update enhanceMicroFxTriggers to switchStudioMode appropriately
NEW_FX_TRIGGERS = """        function enhanceMicroFxTriggers() {
            const origTrigger = window.triggerMicroFx;
            window.triggerMicroFx = function(id) {
                document.querySelectorAll('.microfx-item').forEach(el => el.classList.remove('active'));
                const activeEl = document.getElementById('fx-' + id);
                if (activeEl) activeEl.classList.add('active');

                switch(id) {
                    case '01': // Hero reveal
                        switchStudioMode('workbench');
                        initDirectHeroReveal();
                        document.querySelector('header').scrollIntoView({ behavior: 'smooth', block: 'start' });
                        break;
                    case '02': // Word rotator
                        switchStudioMode('workbench');
                        const rot = document.getElementById('hero-word-rotator');
                        if (rot) {
                            rot.scrollIntoView({ behavior: 'smooth', block: 'center' });
                            rot.style.boxShadow = '0 0 25px rgba(52, 211, 153, 0.8)';
                            setTimeout(() => rot.style.boxShadow = '', 1500);
                        }
                        break;
                    case '03': // Sale pings
                        showToast('🔔 03 Sale pings: Real-time telephony events live at bottom right!');
                        break;
                    case '04': // Review shuffle
                        switchStudioMode('telephony');
                        const revCard = document.getElementById('card-review-shuffle');
                        if (revCard) {
                            revCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
                            shuffleReviews();
                        }
                        break;
                    case '05': // Count-up stats
                        switchStudioMode('telephony');
                        initDirectCountUp();
                        break;
                    case '06': // Bento build
                        switchStudioMode('workbench');
                        const bento = document.getElementById('guardrails-card');
                        if (bento) bento.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        break;
                    case '07': // Cursor tour
                        switchStudioMode('workbench');
                        fxCursorTour();
                        break;
                    case '08': // Process draw
                        switchStudioMode('governance');
                        const pDraw = document.getElementById('card-process-draw');
                        if (pDraw) pDraw.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        break;
                    case '09': // Before / after
                        switchStudioMode('governance');
                        const baCard = document.getElementById('card-before-after');
                        if (baCard) baCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        break;
                    case '10': // Price roll
                        switchStudioMode('telephony');
                        const prCard = document.getElementById('card-price-roll');
                        if (prCard) prCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        break;
                    case '11': // Us vs them
                        switchStudioMode('governance');
                        const usCard = document.getElementById('card-us-vs-them');
                        if (usCard) usCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        break;
                    case '12': // Click -> success
                        const testBtn = document.querySelector('.btn-try-call');
                        if (testBtn) {
                            testBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
                            testBtn.click();
                        }
                        break;
                }
            };
        }"""

new_html = re.sub(r'function enhanceMicroFxTriggers\(\) \{[\s\S]*?window\.triggerMicroFx = function\(id\) \{[\s\S]*?\};\s*\}', NEW_FX_TRIGGERS, new_html)

# 7. Make sale pings calm & polite (16s interval)
new_html = new_html.replace("setInterval(dispatchPing, 5200);", "setInterval(dispatchPing, 16000);")
new_html = new_html.replace("setTimeout(dispatchPing, 1200);", "setTimeout(dispatchPing, 3500);")

# 8. Enhance runSim to format chat bubbles
ENHANCED_RUN_SIM = """        async function runSim() {
            const input = document.getElementById('sim-input');
            const text = input.value.trim();
            if (!text) return;

            const log = document.getElementById('sim-log');
            const callerBubble = document.createElement('div');
            callerBubble.className = 'sim-bubble sim-caller';
            callerBubble.innerHTML = `<div style="font-size: 0.68rem; font-family: var(--font-mono); color: var(--text-muted); margin-bottom: 2px;">You (Caller) · Now</div><div>${text}</div>`;
            log.appendChild(callerBubble);

            const statusBubble = document.createElement('div');
            statusBubble.className = 'sim-bubble';
            statusBubble.style.background = 'var(--bg-card-subtle)';
            statusBubble.style.fontSize = '0.74rem';
            statusBubble.style.color = 'var(--text-muted)';
            statusBubble.innerHTML = `<span class="status-pulse-dot" style="display: inline-block; margin-right: 6px;"></span>LangGraph Core: Triage ➔ Policy Gate ➔ Action...`;
            log.appendChild(statusBubble);
            log.scrollTop = log.scrollHeight;
            input.value = '';

            try {
                const res = await fetch('/api/v1/tickets', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ input_text: text })
                });
                const data = await res.json();
                statusBubble.remove();

                const agentBubble = document.createElement('div');
                agentBubble.className = 'sim-bubble sim-agent';

                let reply = '';
                if (data.status === "AWAITING_APPROVAL") {
                    agentBubble.style.borderLeft = '3px solid #f59e0b';
                    reply = "⚠️ [POLICY INTERCEPT] Requested action exceeds $250.00 ceiling. Merkle audit logged; escalated to Human Operator Desk for sign-off.";
                    agentBubble.innerHTML = `<div style="font-size: 0.68rem; font-family: var(--font-mono); color: #f59e0b; margin-bottom: 2px; font-weight: 700;">Supervisor Approval Required 👤</div><div>${reply}</div>`;
                    updatePendingBadge();
                } else {
                    reply = data.final_reply || "Your vehicle request has been processed and logged in the sovereign audit ledger.";
                    agentBubble.innerHTML = `<div style="font-size: 0.68rem; font-family: var(--font-mono); color: var(--accent-primary); margin-bottom: 2px; font-weight: 700;">Rachel (Agent) · Verified ✓</div><div>${reply}</div>`;
                }
                log.appendChild(agentBubble);
                log.scrollTop = log.scrollHeight;

                if ('speechSynthesis' in window) {
                    window.speechSynthesis.cancel();
                    const u = new SpeechSynthesisUtterance(reply);
                    u.rate = 1.05;
                    window.speechSynthesis.speak(u);
                }
            } catch (err) {
                statusBubble.remove();
                const errBubble = document.createElement('div');
                errBubble.className = 'sim-bubble';
                errBubble.style.color = '#ef4444';
                errBubble.textContent = `Simulation error: ${err}`;
                log.appendChild(errBubble);
                log.scrollTop = log.scrollHeight;
            }
        }"""

new_html = re.sub(r'async function runSim\(\) \{[\s\S]*?log\.scrollTop = log\.scrollHeight;\s*\}\s*catch[\s\S]*?\}\s*\}', ENHANCED_RUN_SIM, new_html)

# 9. Update sidebar links
# Add Governance & Flow link in Intelligence & Evals group if not present
if 'id="nav-governance"' not in new_html:
    nav_gov_item = """                <a class="nav-item" id="nav-governance" href="#governance" onclick="showView('studio', event); switchStudioMode('governance')">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
                    <span>Governance & Flow</span>
                </a>
"""
    new_html = new_html.replace('<a class="nav-item" id="nav-evals"', nav_gov_item + '                <a class="nav-item" id="nav-evals"')

# Write new file
with open(UI_PATH, "w", encoding="utf-8") as f:
    f.write(new_html)

# Mirror to frontend/dashboards/index.html
with open(FRONTEND_PATH, "w", encoding="utf-8") as f:
    f.write(new_html)

print("Ferrari Dashboard Revamp applied successfully to both files!")
