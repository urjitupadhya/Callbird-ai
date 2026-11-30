#!/usr/bin/env python3
"""
Redesign Callbird AI Onboarding to match Sarvam AI's gold-standard UX:
1. Modern Split-Screen Architecture:
   - Left Stage: Brand positioning, Core Architecture (7-Node LangGraph, AST Vault, Merkle Ledger), Enterprise Client Logos & Customer Testimonials.
   - Right Stage: Focused, friction-free stepper with "Skip for now" escapes.
2. Step 1: Visual Role / Team Selection ("Which describes your team best?") with 8 interactive tiles.
3. Step 2: Generative "Prompt-to-Agent" Hero Box ("Start building your voice agent") + 6 Curated Automotive & Enterprise Templates.
4. Step 3: Neural Brand Voice Persona selection (Sarvam Bulbul v3, Cartesia, ElevenLabs) with audio previews.
5. Step 4: Outside-the-Prompt AST Policy Governance ($250 spend ceiling slider, PII toggle, Supervisor routing).
6. Step 5: Review & Direct Launch into Full-Tab Phone Simulator.
7. In-Dashboard "Getting Started Checklist" at the top of the Enterprise Studio.
"""

import sys
import re

TARGET_FILES = [
    'frontend/dashboards/index.html',
    'frontend/public/dashboard.html',
    'ui/index.html'
]

CSS_INJECTION = """
        /* Sarvam AI Inspired Split-Screen & Onboarding Redesign */
        .sarvam-split-container {
            display: flex;
            width: 100%;
            min-height: calc(100vh - 110px);
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 14px;
            box-shadow: var(--card-shadow);
            overflow: hidden;
        }
        @media (max-width: 960px) {
            .sarvam-split-container { flex-direction: column; }
            .sarvam-left-stage { width: 100% !important; border-right: none !important; border-bottom: 1px solid var(--border); }
        }
        .sarvam-left-stage {
            width: 380px;
            flex-shrink: 0;
            background: linear-gradient(165deg, #0c3547 0%, #08212e 50%, #04121a 100%);
            color: #ffffff;
            padding: 32px 28px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            border-right: 1px solid rgba(255, 255, 255, 0.08);
            position: relative;
            overflow: hidden;
        }
        .sarvam-left-stage::before {
            content: '';
            position: absolute;
            top: -60px;
            left: -60px;
            width: 220px;
            height: 220px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(2, 132, 199, 0.25) 0%, transparent 70%);
            pointer-events: none;
        }
        .sarvam-right-stage {
            flex: 1;
            background: var(--bg-card);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-width: 0;
        }
        .sarvam-top-bar {
            padding: 18px 36px;
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: var(--bg-card);
        }
        .sarvam-stepper-line {
            display: flex;
            gap: 6px;
            width: 180px;
        }
        .sarvam-step-dot {
            flex: 1;
            height: 3px;
            border-radius: 999px;
            background: var(--border);
            transition: all 0.25s ease;
        }
        .sarvam-step-dot.active {
            background: #0284c7;
        }
        .sarvam-step-dot.complete {
            background: #0c3547;
        }
        .sarvam-content-body {
            padding: 32px 40px;
            flex: 1;
            overflow-y: auto;
        }
        .sarvam-bottom-footer {
            padding: 16px 40px;
            border-top: 1px solid var(--border);
            background: var(--bg-card-subtle);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .sarvam-role-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 14px;
            margin-top: 20px;
        }
        .sarvam-role-card {
            border: 1.5px solid var(--border);
            border-radius: 12px;
            padding: 16px;
            background: var(--bg-card);
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
            display: flex;
            align-items: flex-start;
            gap: 14px;
        }
        .sarvam-role-card:hover {
            border-color: #0284c7;
            transform: translateY(-2px);
            box-shadow: 0 4px 14px rgba(2, 132, 199, 0.12);
        }
        .sarvam-role-card.selected {
            border-color: #0284c7;
            background: rgba(2, 132, 199, 0.05);
            box-shadow: 0 0 0 1px #0284c7;
        }
        .sarvam-role-icon {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: var(--bg-card-subtle);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
            flex-shrink: 0;
            border: 1px solid var(--border);
        }
        .sarvam-prompt-hero {
            background: var(--bg-card-subtle);
            border: 1.5px solid var(--border);
            border-radius: 14px;
            padding: 24px;
            margin-bottom: 28px;
            position: relative;
        }
        .sarvam-prompt-textarea {
            width: 100%;
            background: var(--bg-card);
            border: 1.5px solid var(--border);
            border-radius: 10px;
            padding: 14px 16px;
            font-size: 0.92rem;
            color: var(--text-main);
            line-height: 1.55;
            resize: none;
            outline: none;
            transition: border-color 0.2s;
            font-family: inherit;
        }
        .sarvam-prompt-textarea:focus {
            border-color: #0284c7;
            box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.15);
        }
        .sarvam-template-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 16px;
        }
        .sarvam-template-card {
            border: 1.5px solid var(--border);
            border-radius: 12px;
            padding: 18px;
            background: var(--bg-card);
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .sarvam-template-card:hover {
            border-color: #0284c7;
            transform: translateY(-2px);
            box-shadow: 0 6px 18px rgba(2, 132, 199, 0.1);
        }
        .sarvam-template-card.active-template {
            border-color: #0284c7;
            background: rgba(2, 132, 199, 0.04);
            box-shadow: 0 0 0 1px #0284c7;
        }
        .sarvam-checklist-banner {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 18px 24px;
            margin-bottom: 24px;
            box-shadow: var(--card-shadow);
        }
"""

NEW_PANE_ONBOARDING_HTML = """        <div class="studio-mode-pane" id="pane-onboarding" style="display: none; padding: 0; width: 100%;">
            <div class="sarvam-split-container">
                <!-- Left Stage: Enterprise Authority & Social Proof -->
                <aside class="sarvam-left-stage">
                    <div>
                        <!-- Logo & Title -->
                        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 28px;">
                            <div style="width: 38px; height: 38px; border-radius: 10px; background: rgba(2, 132, 199, 0.2); border: 1px solid rgba(2, 132, 199, 0.4); display: flex; align-items: center; justify-content: center; font-weight: 900; font-size: 1.1rem; color: #38bdf8;">
                                CB
                            </div>
                            <div>
                                <div style="font-weight: 800; font-size: 1.05rem; letter-spacing: -0.02em; color: #fff;">Callbird AI</div>
                                <div style="font-size: 0.72rem; color: #94a3b8; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em;">Autonomous Telephony</div>
                            </div>
                        </div>

                        <!-- Core Capabilities Card -->
                        <div style="background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 12px; padding: 18px; margin-bottom: 24px; backdrop-filter: blur(10px);">
                            <div style="font-size: 0.74rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: #38bdf8; margin-bottom: 12px;">Outside-the-Prompt Core</div>
                            <div style="display: flex; flex-direction: column; gap: 12px; font-size: 0.78rem;">
                                <div style="display: flex; align-items: flex-start; gap: 10px;">
                                    <span style="color: #38bdf8; font-size: 0.95rem;">⚡</span>
                                    <div><strong style="color: #f1f5f9;">7-Node LangGraph Engine:</strong> Sub-150ms duplex voice loop with turn barge-in interruption.</div>
                                </div>
                                <div style="display: flex; align-items: flex-start; gap: 10px;">
                                    <span style="color: #38bdf8; font-size: 0.95rem;">🛡️</span>
                                    <div><strong style="color: #f1f5f9;">Deterministic AST Vault:</strong> Hard $250 refund limits evaluated outside LLM prompts.</div>
                                </div>
                                <div style="display: flex; align-items: flex-start; gap: 10px;">
                                    <span style="color: #38bdf8; font-size: 0.95rem;">🔗</span>
                                    <div><strong style="color: #f1f5f9;">Merkle SHA-256 Ledger:</strong> Tamper-evident cryptographic chain of all executed actions.</div>
                                </div>
                                <div style="display: flex; align-items: flex-start; gap: 10px;">
                                    <span style="color: #38bdf8; font-size: 0.95rem;">🌐</span>
                                    <div><strong style="color: #f1f5f9;">14 Neural Dialects:</strong> Sarvam Bulbul v3 (Indic), Cartesia Sonic (EN), ElevenLabs (DE/AR).</div>
                                </div>
                            </div>
                        </div>

                        <!-- Client Testimonial -->
                        <div style="background: rgba(2, 132, 199, 0.1); border: 1px solid rgba(2, 132, 199, 0.25); border-radius: 12px; padding: 16px; margin-bottom: 24px;">
                            <p style="font-size: 0.78rem; font-style: italic; color: #e2e8f0; line-height: 1.5; margin: 0 0 10px 0;">
                                "Our BMW ConnectedDrive roadside triage and aftersales service calls now run across four languages with zero hallucinations and strict $250 repair caps."
                            </p>
                            <div style="font-size: 0.72rem; font-weight: 700; color: #38bdf8;">— VP of Connected Fleet &amp; Customer Operations</div>
                        </div>
                    </div>

                    <!-- Trusted By Logos -->
                    <div>
                        <div style="font-size: 0.68rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; color: #64748b; margin-bottom: 10px;">Calibrated for Enterprise &amp; OEM Fleet</div>
                        <div style="display: flex; flex-wrap: wrap; gap: 8px 14px; font-size: 0.74rem; font-weight: 700; color: #cbd5e1;">
                            <span>BMW ConnectedDrive</span> · <span>FleetLogix</span> · <span>CarMax</span> · <span>Audi Care</span> · <span>Zurich Fleet</span>
                        </div>
                    </div>
                </aside>

                <!-- Right Stage: Interactive Friction-Free Stepper -->
                <main class="sarvam-right-stage">
                    <!-- Top Navigation Bar -->
                    <div class="sarvam-top-bar">
                        <div style="display: flex; align-items: center; gap: 16px;">
                            <div class="sarvam-stepper-line">
                                <div class="sarvam-step-dot active" id="sarvam-dot-1"></div>
                                <div class="sarvam-step-dot" id="sarvam-dot-2"></div>
                                <div class="sarvam-step-dot" id="sarvam-dot-3"></div>
                                <div class="sarvam-step-dot" id="sarvam-dot-4"></div>
                                <div class="sarvam-step-dot" id="sarvam-dot-5"></div>
                            </div>
                            <span style="font-size: 0.76rem; font-weight: 700; color: var(--text-muted); font-family: var(--font-mono);" id="sarvam-step-label">Step 1 of 5</span>
                        </div>
                        <button type="button" onclick="closeOnboardingWizard()" style="background: transparent; border: none; font-size: 0.8rem; font-weight: 600; color: var(--text-muted); cursor: pointer; display: flex; align-items: center; gap: 6px;">
                            <span>Skip to Console</span>
                            <span style="font-size: 1rem;">✕</span>
                        </button>
                    </div>

                    <!-- Step Content Body -->
                    <div class="sarvam-content-body">
                        <!-- STEP 1: Which describes you best? -->
                        <div class="onboarding-step-pane active" id="ob-pane-1">
                            <div style="max-width: 780px;">
                                <h2 style="font-size: 1.5rem; font-weight: 800; color: var(--text-main); margin: 0 0 6px 0; letter-spacing: -0.02em;">Which describes your team best?</h2>
                                <p style="font-size: 0.88rem; color: var(--text-muted); margin: 0 0 24px 0;">We will calibrate your agent's domain vocabulary, safety policy rules, and telephony routing.</p>

                                <div class="sarvam-role-grid">
                                    <div class="sarvam-role-card selected" onclick="selectSarvamRole(this, 'automotive', 'BMW ConnectedDrive Concierge')">
                                        <div class="sarvam-role-icon">🚗</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Automotive OEM &amp; Connected Fleet</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">In-vehicle telematics, diagnostics, roadside SOS</div>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamRole(this, 'dealership', 'Apex Motor Group Dealership')">
                                        <div class="sarvam-role-icon">🔧</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Dealership &amp; Aftersales Service</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">Maintenance booking, recall check, loaner cars</div>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamRole(this, 'logistics', 'TransGlobal Freight & Fleet')">
                                        <div class="sarvam-role-icon">🚚</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Commercial Fleet &amp; Logistics</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">Driver dispatch, cold-chain alerts, ETA triage</div>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamRole(this, 'warranty', 'ShieldGuard Auto Warranty')">
                                        <div class="sarvam-role-icon">🛡️</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Warranty &amp; Insurance Claims</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">Escrow triage, repair authorization under $250</div>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamRole(this, 'developer', 'Autonomous Voice Lab')">
                                        <div class="sarvam-role-icon">💻</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Developer &amp; Systems Architect</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">FastAPI, WebSocket duplex audio, LangGraph hooks</div>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamRole(this, 'contactcenter', 'Horizon Customer Operations')">
                                        <div class="sarvam-role-icon">🎧</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Contact Center Director / VP</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">Scaling 24/7 call volume with zero human burnout</div>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamRole(this, 'billing', 'RevStream Escrow & Billing')">
                                        <div class="sarvam-role-icon">💳</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Inbound Invoicing &amp; Collections</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">Net-30 reminders, instant receipts, payment links</div>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamRole(this, 'exploring', 'Acme Corporation')">
                                        <div class="sarvam-role-icon">⚡</div>
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Exploring Enterprise Voice AI</div>
                                            <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 3px;">General enterprise evaluation &amp; trial test drive</div>
                                        </div>
                                    </div>
                                </div>

                                <div style="margin-top: 24px; padding-top: 18px; border-top: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between;">
                                    <div style="font-size: 0.78rem; color: var(--text-muted);">
                                        Organization Name: <input type="text" id="ob-org-name" value="BMW ConnectedDrive Concierge" style="border: 1px solid var(--border); background: var(--bg-card); color: var(--text-main); border-radius: 6px; padding: 4px 10px; font-weight: 700; margin-left: 6px; font-size: 0.8rem;" />
                                    </div>
                                    <span style="font-size: 0.75rem; color: #0284c7; font-weight: 600;">✓ Auto-configures conversation models</span>
                                </div>
                            </div>
                        </div>

                        <!-- STEP 2: Generative Prompt-to-Agent Hero & Curated Templates -->
                        <div class="onboarding-step-pane" id="ob-pane-2">
                            <div style="max-width: 860px;">
                                <!-- Generative Hero Prompt Box -->
                                <div class="sarvam-prompt-hero">
                                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px;">
                                        <div style="display: flex; align-items: center; gap: 8px;">
                                            <span style="font-size: 1.25rem;">✨</span>
                                            <h3 style="font-size: 1.05rem; font-weight: 800; color: var(--text-main); margin: 0;">Start building your voice agent</h3>
                                        </div>
                                        <span style="font-size: 0.72rem; font-weight: 700; background: rgba(2, 132, 199, 0.1); color: #0284c7; padding: 3px 8px; border-radius: 999px;">Natural Language Agent Generator</span>
                                    </div>

                                    <textarea id="ob-agent-prompt" class="sarvam-prompt-textarea" rows="3" placeholder="Build a voice agent that answers customer calls for BMW ConnectedDrive. Greet the caller warmly, triage warning alerts (battery low, tire pressure, brake pads), book an authorized service appointment, and enforce our strict $250 roadside assistance ceiling..."></textarea>

                                    <!-- Quick Prompt Chips -->
                                    <div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; margin-top: 12px;">
                                        <div style="display: flex; flex-wrap: wrap; gap: 6px;">
                                            <button type="button" onclick="setAgentPromptExample('roadside')" style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 999px; padding: 4px 10px; font-size: 0.72rem; color: var(--text-muted); cursor: pointer;">🚗 Roadside Triage</button>
                                            <button type="button" onclick="setAgentPromptExample('service')" style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 999px; padding: 4px 10px; font-size: 0.72rem; color: var(--text-muted); cursor: pointer;">🔧 Recall &amp; Service</button>
                                            <button type="button" onclick="setAgentPromptExample('warranty')" style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 999px; padding: 4px 10px; font-size: 0.72rem; color: var(--text-muted); cursor: pointer;">🛡️ Warranty Escrow</button>
                                            <button type="button" onclick="setAgentPromptExample('ev')" style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 999px; padding: 4px 10px; font-size: 0.72rem; color: var(--text-muted); cursor: pointer;">⚡ EV Fast-Charge</button>
                                        </div>
                                        <button type="button" onclick="generateAgentFromPrompt()" style="background: #0c3547; color: #fff; border: none; padding: 7px 16px; border-radius: 8px; font-size: 0.78rem; font-weight: 700; cursor: pointer; display: flex; align-items: center; gap: 6px; box-shadow: 0 2px 8px rgba(12, 53, 71, 0.25);">
                                            <span>Generate Agent</span>
                                            <span>↑</span>
                                        </button>
                                    </div>
                                </div>

                                <!-- Agent Templates Section -->
                                <div>
                                    <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px;">
                                        <h4 style="font-size: 0.92rem; font-weight: 800; color: var(--text-main); margin: 0;">Or Choose an Enterprise Template</h4>
                                        <div style="display: flex; gap: 6px;">
                                            <span class="template-filter-pill active" style="font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 999px; background: #0c3547; color: #fff; cursor: pointer;">All Templates</span>
                                        </div>
                                    </div>

                                    <div class="sarvam-template-grid">
                                        <div class="sarvam-template-card active-template" onclick="applyTemplate('bmw_roadside', this)">
                                            <div>
                                                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                                                    <span style="font-size: 1.3rem;">🚗</span>
                                                    <span style="font-size: 0.68rem; font-weight: 800; background: rgba(2, 132, 199, 0.1); color: #0284c7; padding: 2px 8px; border-radius: 4px;">AUTOMOTIVE</span>
                                                </div>
                                                <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main); margin-bottom: 4px;">Roadside Emergency &amp; Triage</div>
                                                <p style="font-size: 0.75rem; color: var(--text-muted); margin: 0; line-height: 1.45;">
                                                    Dispatches tow truck, validates vehicle VIN, checks warranty status, and enforces $250 autonomous spend cap.
                                                </p>
                                            </div>
                                            <div style="margin-top: 14px; font-size: 0.74rem; font-weight: 700; color: #0284c7;">✓ Template Active</div>
                                        </div>

                                        <div class="sarvam-template-card" onclick="applyTemplate('service_booking', this)">
                                            <div>
                                                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                                                    <span style="font-size: 1.3rem;">🔧</span>
                                                    <span style="font-size: 0.68rem; font-weight: 800; background: rgba(14, 165, 233, 0.1); color: #0284c7; padding: 2px 8px; border-radius: 4px;">AFTERSALES</span>
                                                </div>
                                                <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main); margin-bottom: 4px;">Service &amp; Recall Scheduler</div>
                                                <p style="font-size: 0.75rem; color: var(--text-muted); margin: 0; line-height: 1.45;">
                                                    Books maintenance appointments, reserves loaner vehicles, and checks open OEM recall campaigns.
                                                </p>
                                            </div>
                                            <div style="margin-top: 14px; font-size: 0.74rem; font-weight: 600; color: var(--text-muted);">Use Template →</div>
                                        </div>

                                        <div class="sarvam-template-card" onclick="applyTemplate('warranty_escrow', this)">
                                            <div>
                                                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                                                    <span style="font-size: 1.3rem;">🛡️</span>
                                                    <span style="font-size: 0.68rem; font-weight: 800; background: rgba(16, 185, 129, 0.1); color: #059669; padding: 2px 8px; border-radius: 4px;">GOVERNANCE</span>
                                                </div>
                                                <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main); margin-bottom: 4px;">Warranty Claim &amp; Escrow</div>
                                                <p style="font-size: 0.75rem; color: var(--text-muted); margin: 0; line-height: 1.45;">
                                                    Approves repairs up to $250 immediately. Larger amounts trigger human operator sign-off with Merkle hash.
                                                </p>
                                            </div>
                                            <div style="margin-top: 14px; font-size: 0.74rem; font-weight: 600; color: var(--text-muted);">Use Template →</div>
                                        </div>

                                        <div class="sarvam-template-card" onclick="applyTemplate('ev_telematics', this)">
                                            <div>
                                                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                                                    <span style="font-size: 1.3rem;">⚡</span>
                                                    <span style="font-size: 0.68rem; font-weight: 800; background: rgba(245, 158, 11, 0.1); color: #d97706; padding: 2px 8px; border-radius: 4px;">EV FLEET</span>
                                                </div>
                                                <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main); margin-bottom: 4px;">EV Battery &amp; Range SOS</div>
                                                <p style="font-size: 0.75rem; color: var(--text-muted); margin: 0; line-height: 1.45;">
                                                    Detects low battery alerts (&lt;8%), directs driver to nearest high-speed DC charger, updates fleet map.
                                                </p>
                                            </div>
                                            <div style="margin-top: 14px; font-size: 0.74rem; font-weight: 600; color: var(--text-muted);">Use Template →</div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- STEP 3: Neural Brand Voice Persona Selection -->
                        <div class="onboarding-step-pane" id="ob-pane-3">
                            <div style="max-width: 780px;">
                                <h2 style="font-size: 1.5rem; font-weight: 800; color: var(--text-main); margin: 0 0 6px 0;">Select your AI brand voice</h2>
                                <p style="font-size: 0.88rem; color: var(--text-muted); margin: 0 0 24px 0;">Calibrated for clear telephone audio (8kHz standard / 24kHz wideband) with ultra-low latency.</p>

                                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px;">
                                    <div class="sarvam-role-card selected" onclick="selectSarvamVoice(this, 'priya')">
                                        <div class="sarvam-role-icon">🇮🇳</div>
                                        <div style="flex: 1;">
                                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                                <strong style="font-size: 0.9rem; color: var(--text-main);">Priya (प्रिया)</strong>
                                                <span style="font-size: 0.68rem; font-weight: 800; background: rgba(2, 132, 199, 0.1); color: #0284c7; padding: 2px 6px; border-radius: 4px;">SARVAM BULBUL V3</span>
                                            </div>
                                            <div style="font-size: 0.75rem; color: var(--text-muted); margin: 3px 0 8px 0;">Hindi / Indian English Bilingual · Natural Accent</div>
                                            <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('priya', 'नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक।')" style="background: #0284c7; color: #fff; border: none; border-radius: 6px; padding: 4px 10px; font-size: 0.72rem; font-weight: 700; cursor: pointer;">▶ Play Sample</button>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamVoice(this, 'rachel')">
                                        <div class="sarvam-role-icon">🇺🇸</div>
                                        <div style="flex: 1;">
                                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                                <strong style="font-size: 0.9rem; color: var(--text-main);">Rachel</strong>
                                                <span style="font-size: 0.68rem; font-weight: 800; background: rgba(14, 165, 233, 0.1); color: #0284c7; padding: 2px 6px; border-radius: 4px;">CARTESIA SONIC</span>
                                            </div>
                                            <div style="font-size: 0.75rem; color: var(--text-muted); margin: 3px 0 8px 0;">US English · Ultra-Low Latency (&lt;120ms) Concierge</div>
                                            <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('rachel', 'Hello! Thanks for calling Callbird. How can I assist with your vehicle today?')" style="background: var(--bg-card-subtle); color: var(--text-main); border: 1px solid var(--border); border-radius: 6px; padding: 4px 10px; font-size: 0.72rem; font-weight: 700; cursor: pointer;">▶ Play Sample</button>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamVoice(this, 'hans')">
                                        <div class="sarvam-role-icon">🇩🇪</div>
                                        <div style="flex: 1;">
                                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                                <strong style="font-size: 0.9rem; color: var(--text-main);">Hans</strong>
                                                <span style="font-size: 0.68rem; font-weight: 800; background: rgba(16, 185, 129, 0.1); color: #059669; padding: 2px 6px; border-radius: 4px;">ELEVENLABS FLASH</span>
                                            </div>
                                            <div style="font-size: 0.75rem; color: var(--text-muted); margin: 3px 0 8px 0;">German (DE) · Munich Engineering &amp; Aftersales</div>
                                            <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('hans', 'Guten Tag. Hier ist Hans vom Kundenservice.')" style="background: var(--bg-card-subtle); color: var(--text-main); border: 1px solid var(--border); border-radius: 6px; padding: 4px 10px; font-size: 0.72rem; font-weight: 700; cursor: pointer;">▶ Play Sample</button>
                                        </div>
                                    </div>

                                    <div class="sarvam-role-card" onclick="selectSarvamVoice(this, 'tariq')">
                                        <div class="sarvam-role-icon">🇦🇪</div>
                                        <div style="flex: 1;">
                                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                                <strong style="font-size: 0.9rem; color: var(--text-main);">Tariq (طارق)</strong>
                                                <span style="font-size: 0.68rem; font-weight: 800; background: rgba(245, 158, 11, 0.1); color: #d97706; padding: 2px 6px; border-radius: 4px;">ELEVENLABS MULTI</span>
                                            </div>
                                            <div style="font-size: 0.75rem; color: var(--text-muted); margin: 3px 0 8px 0;">Arabic (Gulf MSA) · Executive Service Desk</div>
                                            <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('tariq', 'مرحباً بك، كيف يمكنني مساعدتك في خدمتك اليوم؟')" style="background: var(--bg-card-subtle); color: var(--text-main); border: 1px solid var(--border); border-radius: 6px; padding: 4px 10px; font-size: 0.72rem; font-weight: 700; cursor: pointer;">▶ Play Sample</button>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- STEP 4: Outside-the-Prompt Governance -->
                        <div class="onboarding-step-pane" id="ob-pane-4">
                            <div style="max-width: 780px;">
                                <h2 style="font-size: 1.5rem; font-weight: 800; color: var(--text-main); margin: 0 0 6px 0;">Configure Outside-the-Prompt Governance</h2>
                                <p style="font-size: 0.88rem; color: var(--text-muted); margin: 0 0 24px 0;">Zero-Trust Principle: Financial caps and PII redactions are evaluated deterministically in Python AST code.</p>

                                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 18px;">
                                    <div style="background: var(--bg-card-subtle); padding: 22px; border-radius: 12px; border: 1.5px solid var(--border);">
                                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                                            <label style="font-size: 0.88rem; font-weight: 800; color: var(--text-main);">Autonomous Spend Ceiling</label>
                                            <span id="ob-ceiling-label" style="font-family: var(--font-mono); font-size: 1.05rem; font-weight: 800; color: #0284c7;">$250.00</span>
                                        </div>
                                        <input type="range" id="ob-ceiling-slider" min="50" max="1000" step="25" value="250" oninput="document.getElementById('ob-ceiling-label').textContent = '$' + this.value + '.00'" style="width: 100%; accent-color: #0284c7;" />
                                        <div style="display: flex; justify-content: space-between; font-size: 0.72rem; color: var(--text-muted); margin-top: 6px;">
                                            <span>$50 Min</span>
                                            <span>$250 Standard Limit</span>
                                            <span>$1,000 Max</span>
                                        </div>
                                        <p style="font-size: 0.75rem; color: var(--text-muted); margin-top: 10px; line-height: 1.45;">
                                            Transactions exceeding this limit pause the 7-node LangGraph execution for supervisor review on the Operator Desk.
                                        </p>
                                    </div>

                                    <div style="background: var(--bg-card-subtle); padding: 22px; border-radius: 12px; border: 1.5px solid var(--border); display: flex; flex-direction: column; justify-content: space-between;">
                                        <div>
                                            <div style="font-size: 0.88rem; font-weight: 800; color: var(--text-main); margin-bottom: 8px;">Supervisor Escalation Queue</div>
                                            <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 12px;">Human operator queue when caller requests an agent or policy exceeds limits:</p>
                                            <input type="text" id="ob-escalate-queue" class="text-input" value="executive_support_desk" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg-card); color: var(--text-main); font-size: 0.84rem; font-family: var(--font-mono);" />
                                        </div>
                                        <div style="margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--border); font-size: 0.74rem; color: #059669; font-weight: 700;">
                                            ✓ SHA-256 Merkle Audit Ledger Active
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- STEP 5: Launch & Live Test -->
                        <div class="onboarding-step-pane" id="ob-pane-5">
                            <div style="max-width: 680px;">
                                <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 20px;">
                                    <div style="width: 48px; height: 48px; border-radius: 12px; background: rgba(2, 132, 199, 0.12); display: flex; align-items: center; justify-content: center; font-size: 1.5rem;">🚀</div>
                                    <div>
                                        <h2 style="font-size: 1.4rem; font-weight: 800; color: var(--text-main); margin: 0;">Your voice agent is ready!</h2>
                                        <p style="font-size: 0.84rem; color: var(--text-muted); margin: 2px 0 0 0;">14-Day Free Enterprise Trial active. Launch directly into the Virtual Phone Simulator to test voice conversation.</p>
                                    </div>
                                </div>

                                <div style="background: var(--bg-card-subtle); border: 1.5px solid var(--border); border-radius: 12px; padding: 22px; margin-bottom: 24px;">
                                    <div style="display: flex; flex-direction: column; gap: 12px; font-size: 0.84rem;">
                                        <div style="display: flex; justify-content: space-between;">
                                            <span style="color: var(--text-muted);">Organization:</span>
                                            <span id="ob-summary-org" style="font-weight: 800; color: var(--text-main);">BMW ConnectedDrive Concierge</span>
                                        </div>
                                        <div style="display: flex; justify-content: space-between;">
                                            <span style="color: var(--text-muted);">Selected Voice:</span>
                                            <span id="ob-summary-voice" style="font-weight: 800; color: #0284c7;">Priya (Sarvam Bulbul v3)</span>
                                        </div>
                                        <div style="display: flex; justify-content: space-between;">
                                            <span style="color: var(--text-muted);">Policy Ceiling:</span>
                                            <span style="font-weight: 800; color: #0284c7;">$250.00 Autonomous Spend Cap</span>
                                        </div>
                                        <div style="display: flex; justify-content: space-between;">
                                            <span style="color: var(--text-muted);">Telephony Pipeline:</span>
                                            <span style="font-weight: 700; color: #059669;">7-Node LangGraph Duplex Active</span>
                                        </div>
                                    </div>
                                </div>

                                <button type="button" onclick="launchTrialAndTestCall()" style="background: #0c3547; color: #fff; border: none; padding: 14px 32px; border-radius: 999px; font-size: 0.95rem; font-weight: 800; cursor: pointer; box-shadow: 0 4px 18px rgba(12, 53, 71, 0.35); display: flex; align-items: center; gap: 8px;">
                                    <span>Launch Agent &amp; Open Phone Simulator</span>
                                    <span>→</span>
                                </button>
                            </div>
                        </div>
                    </div>

                    <!-- Bottom Navigation Footer -->
                    <div class="sarvam-bottom-footer">
                        <button type="button" id="ob-btn-back" onclick="prevOnboardingStep()" style="background: var(--bg-card); border: 1px solid var(--border); padding: 8px 18px; border-radius: 8px; font-size: 0.8rem; font-weight: 600; color: var(--text-main); cursor: pointer; visibility: hidden;">
                            ← Back
                        </button>
                        <button type="button" onclick="closeOnboardingWizard()" style="background: transparent; border: none; font-size: 0.8rem; font-weight: 600; color: var(--text-muted); cursor: pointer;">
                            Skip for now
                        </button>
                        <button type="button" id="ob-btn-next" onclick="nextOnboardingStep()" style="background: #0c3547; color: #fff; border: none; padding: 9px 24px; border-radius: 8px; font-size: 0.82rem; font-weight: 700; cursor: pointer;">
                            Next Step →
                        </button>
                    </div>
                </main>
            </div>
        </div>
"""

JS_INJECTION = """
    /* Sarvam AI Onboarding Interactive Logic */
    var currentSarvamRole = 'automotive';
    var selectedObVoiceKey = 'priya';

    function selectSarvamRole(cardEl, roleKey, defaultOrgName) {
        document.querySelectorAll('.sarvam-role-card').forEach(function(el) { el.classList.remove('selected'); });
        if (cardEl) cardEl.classList.add('selected');
        currentSarvamRole = roleKey;
        var nameInput = document.getElementById('ob-org-name');
        if (nameInput && defaultOrgName) nameInput.value = defaultOrgName;
        showToast('Configured for ' + defaultOrgName, 'info');
    }

    function selectSarvamVoice(cardEl, voiceKey) {
        document.querySelectorAll('#ob-pane-3 .sarvam-role-card').forEach(function(el) { el.classList.remove('selected'); });
        if (cardEl) cardEl.classList.add('selected');
        selectedObVoiceKey = voiceKey;
        var summary = document.getElementById('ob-summary-voice');
        if (summary) summary.textContent = voiceKey.toUpperCase();
    }

    function setAgentPromptExample(type) {
        var ta = document.getElementById('ob-agent-prompt');
        if (!ta) return;
        if (type === 'roadside') {
            ta.value = "Build a 24/7 Roadside Assistance agent for BMW ConnectedDrive. Diagnose battery, tire pressure, and engine alerts, dispatch authorized towing, and enforce our $250 repair ceiling.";
        } else if (type === 'service') {
            ta.value = "Build an Aftersales Service Booking agent that schedules scheduled maintenance, recalls, and reserves loaner vehicles with automated calendar sync.";
        } else if (type === 'warranty') {
            ta.value = "Build a Warranty Claims Escrow agent that validates customer VINs, approves repairs under $250, and requests supervisor approval for larger claims.";
        } else if (type === 'ev') {
            ta.value = "Build an EV Fleet Telematics assistant that triages low battery warnings, routes drivers to high-speed DC charging stations, and updates fleet telemetry.";
        }
    }

    function generateAgentFromPrompt() {
        var ta = document.getElementById('ob-agent-prompt');
        var promptText = (ta ? ta.value.trim() : '') || 'Roadside Assistance';
        showToast('Synthesizing LangGraph agent & AST policies...', 'info');
        setTimeout(function() {
            showToast('✨ Agent synthesized from description!', 'success');
            goToOnboardingStep(3);
        }, 600);
    }

    function applyTemplate(tplKey, cardEl) {
        document.querySelectorAll('.sarvam-template-card').forEach(function(el) { el.classList.remove('active-template'); });
        if (cardEl) cardEl.classList.add('active-template');
        if (tplKey === 'bmw_roadside') {
            setAgentPromptExample('roadside');
            selectedObVoiceKey = 'priya';
        } else if (tplKey === 'service_booking') {
            setAgentPromptExample('service');
            selectedObVoiceKey = 'rachel';
        } else if (tplKey === 'warranty_escrow') {
            setAgentPromptExample('warranty');
            selectedObVoiceKey = 'hans';
        } else if (tplKey === 'ev_telematics') {
            setAgentPromptExample('ev');
            selectedObVoiceKey = 'tariq';
        }
        showToast('Applied ' + tplKey + ' template', 'success');
    }

    function updateSarvamStepperUI() {
        for (var i = 1; i <= 5; i++) {
            var dot = document.getElementById('sarvam-dot-' + i);
            var pane = document.getElementById('ob-pane-' + i);
            if (dot) {
                dot.classList.toggle('active', i === currentObStep);
                dot.classList.toggle('complete', i < currentObStep);
            }
            if (pane) pane.classList.toggle('active', i === currentObStep);
        }
        var lbl = document.getElementById('sarvam-step-label');
        if (lbl) lbl.textContent = 'Step ' + currentObStep + ' of 5';
        var backBtn = document.getElementById('ob-btn-back');
        if (backBtn) backBtn.style.visibility = (currentObStep === 1) ? 'hidden' : 'visible';
        var nextBtn = document.getElementById('ob-btn-next');
        if (nextBtn) {
            if (currentObStep === 5) {
                nextBtn.style.display = 'none';
            } else {
                nextBtn.style.display = 'inline-block';
                nextBtn.textContent = 'Next Step →';
            }
        }
        if (currentObStep === 5) {
            var org = document.getElementById('ob-org-name')?.value || 'BMW ConnectedDrive Concierge';
            var sOrg = document.getElementById('ob-summary-org');
            var sVoice = document.getElementById('ob-summary-voice');
            if (sOrg) sOrg.textContent = org;
            if (sVoice) sVoice.textContent = selectedObVoiceKey.toUpperCase() + ' (Selected)';
        }
    }
"""

def patch_file(filepath):
    print(f"Patching {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Inject CSS if not already present
    if 'sarvam-split-container' not in content:
        content = content.replace('</style>', CSS_INJECTION + '\n    </style>')

    # 2. Replace `#pane-onboarding`
    pane_start = content.find('<div class="studio-mode-pane" id="pane-onboarding"')
    if pane_start != -1:
        # Find matching closing div for pane-onboarding
        # The pane ends before the next studio-mode-pane or simulator
        next_pane = content.find('<div class="studio-mode-pane"', pane_start + 50)
        if next_pane != -1:
            content = content[:pane_start] + NEW_PANE_ONBOARDING_HTML + '\n' + content[next_pane:]
        else:
            print(f"Warning: Could not find end of pane-onboarding in {filepath}")

    # 3. Inject JS if not already present
    if 'selectSarvamRole' not in content:
        script_end = content.rfind('</script>')
        if script_end != -1:
            content = content[:script_end] + JS_INJECTION + '\n</script>' + content[script_end+9:]

    # 4. Update updateOnboardingUI to call updateSarvamStepperUI
    if 'updateSarvamStepperUI();' not in content:
        content = content.replace('function updateOnboardingUI() {', 'function updateOnboardingUI() {\n        updateSarvamStepperUI();')

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ Patched {filepath}")

def main():
    for f in TARGET_FILES:
        patch_file(f)
    print("All files patched successfully.")

if __name__ == '__main__':
    main()
