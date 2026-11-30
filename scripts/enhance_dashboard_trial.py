#!/usr/bin/env python3
"""
Enhance Callbird Studio Dashboard with 14-Day Free Enterprise Trial & Guided Organization Onboarding Wizard.
"""

import os
import re

ui_path = os.path.abspath("ui/index.html")
dest_path = os.path.abspath("frontend/public/dashboard.html")

with open(ui_path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. CSS for Trial Banner & Onboarding Wizard
trial_css = """
        /* --- 14-Day Free Enterprise Trial & Guided Onboarding Wizard (Blue & White) --- */
        .trial-header-badge {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            background: rgba(2, 132, 199, 0.08);
            border: 1px solid rgba(2, 132, 199, 0.35);
            border-radius: 9999px;
            padding: 5px 12px;
            cursor: pointer;
            transition: all 0.2s ease;
            user-select: none;
        }
        .trial-header-badge:hover {
            background: rgba(2, 132, 199, 0.16);
            border-color: #0284c7;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(2, 132, 199, 0.2);
        }
        .trial-badge-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #0284c7;
            box-shadow: 0 0 8px #0284c7;
            animation: pulseTrialDot 2s infinite ease-in-out;
        }
        @keyframes pulseTrialDot {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.45; transform: scale(0.85); }
        }
        .trial-badge-text {
            font-size: 0.72rem;
            font-weight: 700;
            color: #0c3547;
            letter-spacing: 0.01em;
            font-family: var(--font);
        }
        [data-theme="dark"] .trial-badge-text {
            color: #38bdf8;
        }
        .trial-badge-org {
            font-size: 0.68rem;
            font-weight: 600;
            background: rgba(2, 132, 199, 0.15);
            color: #0c3547;
            padding: 2px 7px;
            border-radius: 4px;
            font-family: var(--font-mono);
        }
        [data-theme="dark"] .trial-badge-org {
            color: #bae6fd;
            background: rgba(2, 132, 199, 0.3);
        }

        .btn-onboarding-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: #0c3547;
            color: #ffffff;
            border: 1px solid rgba(2, 132, 199, 0.45);
            border-radius: 9999px;
            padding: 7px 15px;
            font-size: 0.75rem;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.2s ease;
            box-shadow: 0 2px 8px rgba(12, 53, 71, 0.2);
        }
        .btn-onboarding-pill:hover {
            background: #082330;
            border-color: #0284c7;
            transform: translateY(-1px);
        }

        /* --- Onboarding Modal Backdrop & Card --- */
        .onboarding-modal-backdrop {
            position: fixed;
            inset: 0;
            background: rgba(6, 11, 19, 0.85);
            backdrop-filter: blur(8px);
            z-index: 10000;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 16px;
            overflow-y: auto;
        }
        .onboarding-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            width: 100%;
            max-width: 680px;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.45);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            animation: modalPop 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }
        .onboarding-header {
            padding: 20px 24px;
            background: var(--bg-card-subtle);
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .onboarding-steps-bar {
            display: flex;
            gap: 8px;
            padding: 12px 24px;
            background: var(--bg-canvas);
            border-bottom: 1px solid var(--border-subtle);
        }
        .onboarding-step-indicator {
            flex: 1;
            height: 4px;
            border-radius: 9999px;
            background: var(--border);
            transition: all 0.3s ease;
        }
        .onboarding-step-indicator.active {
            background: var(--accent-primary);
        }
        .onboarding-step-indicator.complete {
            background: var(--accent-secondary);
        }
        .onboarding-body {
            padding: 24px;
            max-height: 60vh;
            overflow-y: auto;
        }
        .onboarding-footer {
            padding: 16px 24px;
            background: var(--bg-card-subtle);
            border-top: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .onboarding-step-pane {
            display: none;
        }
        .onboarding-step-pane.active {
            display: block;
        }
        .voice-card-select {
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px 14px;
            cursor: pointer;
            transition: all 0.2s ease;
            background: var(--bg-card);
        }
        .voice-card-select:hover {
            border-color: var(--accent-primary);
            background: var(--bg-card-subtle);
        }
        .voice-card-select.selected {
            border-color: var(--accent-primary);
            background: rgba(16, 185, 129, 0.08);
            box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.3);
        }
"""

if "/* --- 14-Day Free Enterprise Trial & Guided Onboarding Wizard --- */" not in content:
    content = content.replace("</style>", trial_css + "\n    </style>")

# 2. Add Trial Pill and Onboarding Button into Header
header_target = '<div class="header-right-actions">'
header_replacement = """<div class="header-right-actions">
                <!-- 14-Day Free Enterprise Trial Badge -->
                <div class="trial-header-badge" id="trial-header-pill" onclick="openOnboardingWizard()" title="14-Day Free Enterprise Trial · Click to configure organization">
                    <span class="trial-badge-dot"></span>
                    <span class="trial-badge-text">14 Days Left · Free Trial</span>
                    <span class="trial-badge-org" id="trial-active-org">🏢 Acme Corp</span>
                </div>

                <!-- Guided Onboarding Wizard Button -->
                <button class="btn-onboarding-pill" onclick="openOnboardingWizard()" title="Configure AI Agent for your Organization">
                    <span>✨</span>
                    <span>Setup Wizard</span>
                </button>"""

if "id=\"trial-header-pill\"" not in content:
    content = content.replace(header_target, header_replacement)

# 3. Add Onboarding Wizard Modal HTML before </body>
onboarding_modal_html = """
    <!-- 14-Day Free Enterprise Trial Guided Onboarding Modal -->
    <div id="onboarding-wizard-modal" class="onboarding-modal-backdrop" style="display: none;" onclick="if(event.target===this) closeOnboardingWizard()">
        <div class="onboarding-card">
            <!-- Header -->
            <div class="onboarding-header">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span style="font-size: 1.4rem;">✨</span>
                    <div>
                        <h2 style="font-size: 1.15rem; font-weight: 800; color: var(--text-main); margin: 0;">Make Callbird AI Work for Your Organization</h2>
                        <p style="font-size: 0.76rem; color: var(--text-muted); margin: 2px 0 0 0;">14-Day Free Enterprise Trial · Full Telephony &amp; Policy Core Active</p>
                    </div>
                </div>
                <button onclick="closeOnboardingWizard()" style="background: transparent; border: none; font-size: 1.3rem; cursor: pointer; color: var(--text-muted);">&times;</button>
            </div>

            <!-- Steps Progress Bar -->
            <div class="onboarding-steps-bar">
                <div class="onboarding-step-indicator active" id="ob-bar-1" title="Step 1: Organization"></div>
                <div class="onboarding-step-indicator" id="ob-bar-2" title="Step 2: Knowledge Base"></div>
                <div class="onboarding-step-indicator" id="ob-bar-3" title="Step 3: Voice Persona"></div>
                <div class="onboarding-step-indicator" id="ob-bar-4" title="Step 4: Safety Guardrails"></div>
                <div class="onboarding-step-indicator" id="ob-bar-5" title="Step 5: Live Test"></div>
            </div>

            <!-- Modal Content Body -->
            <div class="onboarding-body">
                <!-- STEP 1: Organization Profile -->
                <div class="onboarding-step-pane active" id="ob-pane-1">
                    <h3 style="font-size: 1rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Step 1: Your Organization Profile</h3>
                    <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 18px;">Tell us about your company so Callbird configures domain-specific conversation models.</p>

                    <div style="display: flex; flex-direction: column; gap: 14px;">
                        <div>
                            <label style="display: block; font-size: 0.75rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Organization / Company Name</label>
                            <input type="text" id="ob-org-name" class="text-input" placeholder="e.g. Acme Health Clinic, Horizon Logistics, Vertex ERP" value="Acme Corporation" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.85rem;" />
                        </div>

                        <div>
                            <label style="display: block; font-size: 0.75rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Primary Industry / Domain</label>
                            <select id="ob-org-industry" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.85rem; background: var(--bg-card); color: var(--text-main);">
                                <option value="automotive">🚗 Automotive &amp; Connected Fleet Service</option>
                                <option value="healthcare">🏥 Healthcare, Clinics &amp; Patient Triage</option>
                                <option value="finance">💼 Enterprise ERP, Billing &amp; Finance</option>
                                <option value="logistics">📦 Logistics, Cargo &amp; Cold-Chain Dispatch</option>
                                <option value="ecommerce">🛍️ E-Commerce, Retail Orders &amp; Returns</option>
                                <option value="custom">🏢 Custom Enterprise Services</option>
                            </select>
                        </div>

                        <div>
                            <label style="display: block; font-size: 0.75rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Primary Operating Dialect &amp; Language</label>
                            <select id="ob-org-lang" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.85rem; background: var(--bg-card); color: var(--text-main);">
                                <option value="en-US">English (US) · Samantha / Rachel (Ultra-Low Latency)</option>
                                <option value="hi-IN">Hindi / Hinglish Bilingual · Priya (Sarvam Bulbul v3)</option>
                                <option value="en-GB">English (UK) · Marcus (Executive Baritone)</option>
                                <option value="de-DE">German (DE) · Hans (Munich Engineering)</option>
                                <option value="ar-AE">Arabic (Gulf / MSA) · Tareq</option>
                            </select>
                        </div>
                    </div>
                </div>

                <!-- STEP 2: Knowledge Ingestion -->
                <div class="onboarding-step-pane" id="ob-pane-2">
                    <h3 style="font-size: 1rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Step 2: Train Agent on Your Knowledge Base</h3>
                    <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 18px;">Paste standard operating procedures, operating hours, refund rules, or FAQs. The agent grounds all spoken responses strictly on this data.</p>

                    <div style="display: flex; flex-direction: column; gap: 14px;">
                        <div>
                            <label style="display: block; font-size: 0.75rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Document Title</label>
                            <input type="text" id="ob-kb-title" class="text-input" placeholder="e.g. Standard Operating Procedure &amp; Service Hours" value="Customer Support Policy &amp; Hours" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.85rem;" />
                        </div>

                        <div>
                            <label style="display: block; font-size: 0.75rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Reference Document ID</label>
                            <input type="text" id="ob-kb-id" class="text-input" placeholder="e.g. KB-ACME-001" value="KB-ACME-SOP-001" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.85rem; font-family: var(--font-mono);" />
                        </div>

                        <div>
                            <label style="display: block; font-size: 0.75rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Knowledge Content / Policy Guidelines</label>
                            <textarea id="ob-kb-content" rows="4" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.82rem; background: var(--bg-card); color: var(--text-main); line-height: 1.4;">Our service center and customer support desks are open Monday through Friday from 8:00 AM to 6:00 PM, and Saturdays from 9:00 AM to 4:00 PM (closed on Sundays). Standard payment terms follow Net-30 invoicing. Emergency support is available 24/7 with zero waiting time.</textarea>
                        </div>
                    </div>
                </div>

                <!-- STEP 3: Voice Selection -->
                <div class="onboarding-step-pane" id="ob-pane-3">
                    <h3 style="font-size: 1rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Step 3: Select Your AI Brand Voice</h3>
                    <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 18px;">Each persona is bound to an acoustic signature calibrated for telephone networks (8kHz telephony / 24kHz wideband).</p>

                    <div style="display: grid; grid-cols: 1; gap: 10px;" id="ob-voice-grid">
                        <div class="voice-card-select selected" onclick="selectObVoice(this, 'priya')" data-voice="priya">
                            <div style="display: flex; align-items: center; justify-content: space-between;">
                                <div>
                                    <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Priya (प्रिया) · Sarvam Bulbul v3</div>
                                    <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 2px;">Hindi &amp; Indian English Bilingual · Natural Accent</div>
                                </div>
                                <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('priya', 'नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक।')" style="padding: 4px 10px; border-radius: 6px; font-size: 0.72rem; font-weight: 600; background: var(--accent-primary); color: #fff; border: none; cursor: pointer;">▶ Play Sample</button>
                            </div>
                        </div>

                        <div class="voice-card-select" onclick="selectObVoice(this, 'rachel')" data-voice="rachel">
                            <div style="display: flex; align-items: center; justify-content: space-between;">
                                <div>
                                    <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Rachel · ElevenLabs Turbo</div>
                                    <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 2px;">US English · Warm &amp; Empathetic Concierge</div>
                                </div>
                                <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('rachel', 'Hello! Thanks for calling Callbird. How can I assist with your account today?')" style="padding: 4px 10px; border-radius: 6px; font-size: 0.72rem; font-weight: 600; background: var(--border); color: var(--text-main); border: none; cursor: pointer;">▶ Play Sample</button>
                            </div>
                        </div>

                        <div class="voice-card-select" onclick="selectObVoice(this, 'marcus')" data-voice="marcus">
                            <div style="display: flex; align-items: center; justify-content: space-between;">
                                <div>
                                    <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Marcus · Executive Desk</div>
                                    <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 2px;">British English (EN-GB) · Deep Baritone &amp; Trustworthy</div>
                                </div>
                                <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('marcus', 'Good day. Marcus speaking from executive desk support.')" style="padding: 4px 10px; border-radius: 6px; font-size: 0.72rem; font-weight: 600; background: var(--border); color: var(--text-main); border: none; cursor: pointer;">▶ Play Sample</button>
                            </div>
                        </div>

                        <div class="voice-card-select" onclick="selectObVoice(this, 'adam')" data-voice="adam">
                            <div style="display: flex; align-items: center; justify-content: space-between;">
                                <div>
                                    <div style="font-weight: 700; font-size: 0.88rem; color: var(--text-main);">Adam · Claims &amp; Warranty Specialist</div>
                                    <div style="font-size: 0.74rem; color: var(--text-muted); margin-top: 2px;">English (US) · Clear, Crisp &amp; Authoritative</div>
                                </div>
                                <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('adam', 'I have verified your account records against verified policy terms.')" style="padding: 4px 10px; border-radius: 6px; font-size: 0.72rem; font-weight: 600; background: var(--border); color: var(--text-main); border: none; cursor: pointer;">▶ Play Sample</button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- STEP 4: Guardrails -->
                <div class="onboarding-step-pane" id="ob-pane-4">
                    <h3 style="font-size: 1rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Step 4: Configure Deterministic AST Guardrails</h3>
                    <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 18px;">Zero-Trust Principle: Invariants are evaluated strictly in Python AST code outside model prompts.</p>

                    <div style="display: flex; flex-direction: column; gap: 14px;">
                        <div style="background: var(--bg-card-subtle); padding: 14px; border-radius: 10px; border: 1px solid var(--border);">
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                                <label style="font-size: 0.8rem; font-weight: 700; color: var(--text-main);">Autonomous Spend / Refund Ceiling</label>
                                <span id="ob-ceiling-label" style="font-family: var(--font-mono); font-size: 0.85rem; font-weight: 700; color: var(--accent-primary);">$250.00</span>
                            </div>
                            <input type="range" id="ob-ceiling-slider" min="50" max="1000" step="25" value="250" oninput="document.getElementById('ob-ceiling-label').textContent = '$' + this.value + '.00'" style="width: 100%; accent-color: var(--accent-primary);" />
                            <p style="font-size: 0.72rem; color: var(--text-muted); margin-top: 6px;">Actions under this threshold execute autonomously. Higher amounts pause pipeline for supervisor 2-man rule sign-off.</p>
                        </div>

                        <div style="background: var(--bg-card-subtle); padding: 14px; border-radius: 10px; border: 1px solid var(--border);">
                            <div style="font-size: 0.8rem; font-weight: 700; color: var(--text-main); margin-bottom: 4px;">Supervisor Escalation Desk</div>
                            <p style="font-size: 0.72rem; color: var(--text-muted); margin-bottom: 8px;">Target routing queue when intent is unverified or customer requests human agent:</p>
                            <input type="text" id="ob-escalate-queue" class="text-input" value="executive_support_desk" style="width: 100%; padding: 8px 12px; border-radius: 6px; border: 1px solid var(--border); font-size: 0.8rem; font-family: var(--font-mono);" />
                        </div>
                    </div>
                </div>

                <!-- STEP 5: Live Test & Launch -->
                <div class="onboarding-step-pane" id="ob-pane-5">
                    <h3 style="font-size: 1rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Step 5: Review &amp; Activate 14-Day Free Trial</h3>
                    <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 18px;">Your agent is now fully tailored for your organization. Launch trial to start testing live phone calls.</p>

                    <div style="background: var(--bg-card-subtle); border: 1px solid var(--border); border-radius: 12px; padding: 16px; margin-bottom: 18px; font-size: 0.8rem; display: flex; flex-direction: column; gap: 8px;">
                        <div style="display: flex; justify-content: space-between;">
                            <span style="color: var(--text-muted);">Organization:</span>
                            <span id="ob-summary-org" style="font-weight: 700; color: var(--text-main);">Acme Corporation</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span style="color: var(--text-muted);">Domain / Industry:</span>
                            <span id="ob-summary-industry" style="font-weight: 600; color: var(--text-main);">Automotive &amp; Fleet</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span style="color: var(--text-muted);">Selected Voice:</span>
                            <span id="ob-summary-voice" style="font-weight: 600; color: var(--accent-primary);">Priya (Sarvam Bulbul v3)</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span style="color: var(--text-muted);">Knowledge Status:</span>
                            <span style="font-weight: 600; color: #0284c7;">Ready to Index (Live RAG)</span>
                        </div>
                        <div style="display: flex; justify-content: space-between;">
                            <span style="color: var(--text-muted);">Trial Status:</span>
                            <span style="font-weight: 700; color: #0284c7;">14 Days Free · All Features Unlocked</span>
                        </div>
                    </div>

                    <div style="text-align: center; padding: 8px 0;">
                        <button type="button" onclick="launchTrialAndTestCall()" style="background: #0c3547; color: #fff; border: 1px solid #0284c7; padding: 14px 28px; border-radius: 9999px; font-weight: 800; font-size: 0.95rem; cursor: pointer; box-shadow: 0 4px 16px rgba(12, 53, 71, 0.35); transition: all 0.2s ease;">
                            🚀 Launch 14-Day Free Trial &amp; Start Test Call →
                        </button>
                    </div>
                </div>
            </div>

            <!-- Modal Footer -->
            <div class="onboarding-footer">
                <button type="button" id="ob-btn-back" onclick="prevOnboardingStep()" style="background: transparent; border: 1px solid var(--border); padding: 8px 16px; border-radius: 8px; font-size: 0.8rem; font-weight: 600; color: var(--text-muted); cursor: pointer; visibility: hidden;">
                    ← Back
                </button>
                <div style="font-size: 0.72rem; color: var(--text-muted); font-family: var(--font-mono);" id="ob-step-indicator-text">
                    Step 1 of 5
                </div>
                <button type="button" id="ob-btn-next" onclick="nextOnboardingStep()" style="background: var(--accent-primary); color: #fff; border: none; padding: 8px 20px; border-radius: 8px; font-size: 0.8rem; font-weight: 700; cursor: pointer;">
                    Next Step →
                </button>
            </div>
        </div>
    </div>
"""

if "onboarding-wizard-modal" not in content:
    content = content.replace("</body>", onboarding_modal_html + "\n</body>")

# 4. JavaScript Logic for Onboarding Wizard
onboarding_js = """
    // --- 14-Day Free Enterprise Trial & Guided Onboarding Handlers ---
    let currentObStep = 1;
    let selectedObVoiceKey = 'priya';

    function openOnboardingWizard() {
        currentObStep = 1;
        updateOnboardingUI();
        const modal = document.getElementById('onboarding-wizard-modal');
        if (modal) modal.style.display = 'flex';
    }

    function closeOnboardingWizard() {
        const modal = document.getElementById('onboarding-wizard-modal');
        if (modal) modal.style.display = 'none';
    }

    function selectObVoice(el, voiceKey) {
        selectedObVoiceKey = voiceKey;
        document.querySelectorAll('.voice-card-select').forEach(c => c.classList.remove('selected'));
        if (el) el.classList.add('selected');
    }

    function playVoiceSampleText(voiceKey, text) {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance(text);
            u.pitch = (voiceKey === 'priya' || voiceKey === 'rachel') ? 1.1 : 0.95;
            window.speechSynthesis.speak(u);
        }
    }

    function nextOnboardingStep() {
        if (currentObStep < 5) {
            currentObStep++;
            updateOnboardingUI();
        } else {
            launchTrialAndTestCall();
        }
    }

    function prevOnboardingStep() {
        if (currentObStep > 1) {
            currentObStep--;
            updateOnboardingUI();
        }
    }

    function updateOnboardingUI() {
        for (let i = 1; i <= 5; i++) {
            const pane = document.getElementById('ob-pane-' + i);
            const bar = document.getElementById('ob-bar-' + i);
            if (pane) pane.classList.toggle('active', i === currentObStep);
            if (bar) {
                bar.classList.toggle('active', i === currentObStep);
                bar.classList.toggle('complete', i < currentObStep);
            }
        }

        const backBtn = document.getElementById('ob-btn-back');
        const nextBtn = document.getElementById('ob-btn-next');
        const textInd = document.getElementById('ob-step-indicator-text');

        if (backBtn) backBtn.style.visibility = (currentObStep === 1) ? 'hidden' : 'visible';
        if (textInd) textInd.textContent = 'Step ' + currentObStep + ' of 5';

        if (nextBtn) {
            if (currentObStep === 5) {
                nextBtn.style.display = 'none';
            } else {
                nextBtn.style.display = 'inline-block';
                nextBtn.textContent = 'Next Step →';
            }
        }

        if (currentObStep === 5) {
            const orgVal = document.getElementById('ob-org-name')?.value || 'Acme Corporation';
            const indVal = document.getElementById('ob-org-industry')?.options[document.getElementById('ob-org-industry').selectedIndex]?.text || 'Enterprise';
            const summaryOrg = document.getElementById('ob-summary-org');
            const summaryInd = document.getElementById('ob-summary-industry');
            const summaryVoice = document.getElementById('ob-summary-voice');
            if (summaryOrg) summaryOrg.textContent = orgVal;
            if (summaryInd) summaryInd.textContent = indVal;
            if (summaryVoice) summaryVoice.textContent = selectedObVoiceKey.toUpperCase() + ' (Selected)';
        }
    }

    async function launchTrialAndTestCall() {
        const orgName = document.getElementById('ob-org-name')?.value.trim() || 'Acme Corporation';
        const kbTitle = document.getElementById('ob-kb-title')?.value.trim() || 'Customer Support Policy';
        const kbId = document.getElementById('ob-kb-id')?.value.trim() || 'KB-ORG-001';
        const kbContent = document.getElementById('ob-kb-content')?.value.trim() || 'Standard operating procedure';

        // 1. Ingest Knowledge to Backend
        try {
            await fetch('http://localhost:8000/api/v1/knowledge/ingest_custom', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    source_id: kbId,
                    title: kbTitle,
                    content: kbContent,
                    domain: orgName.toLowerCase().replace(/[^a-z0-9]/g, '_')
                })
            });
        } catch (e) {
            console.warn('Knowledge ingest fallback:', e);
        }

        // 2. Persist Organization Trial Settings
        const trialState = {
            orgName: orgName,
            voiceKey: selectedObVoiceKey,
            trialStarted: new Date().toISOString(),
            daysRemaining: 14
        };
        try {
            localStorage.setItem('callbird_trial_org', JSON.stringify(trialState));
        } catch(e) {}

        // 3. Update UI Badges
        const orgChip = document.getElementById('trial-active-org');
        const sidebarOrg = document.getElementById('sidebar-org-name');
        if (orgChip) orgChip.textContent = '🏢 ' + orgName;
        if (sidebarOrg) sidebarOrg.textContent = orgName;

        closeOnboardingWizard();

        // 4. Announce & Launch Virtual Phone Simulator
        if (typeof openTestCallModal === 'function') {
            openTestCallModal();
            const modalAgentName = document.getElementById('modal-agent-name');
            if (modalAgentName) modalAgentName.textContent = selectedObVoiceKey.toUpperCase() + ' (' + orgName + ' Agent)';
        }
    }

    // Auto-init trial organization if saved
    (function initSavedTrial() {
        try {
            const raw = localStorage.getItem('callbird_trial_org');
            if (raw) {
                const data = JSON.parse(raw);
                if (data.orgName) {
                    const orgChip = document.getElementById('trial-active-org');
                    const sidebarOrg = document.getElementById('sidebar-org-name');
                    if (orgChip) orgChip.textContent = '🏢 ' + data.orgName;
                    if (sidebarOrg) sidebarOrg.textContent = data.orgName;
                }
            }
        } catch (e) {}
    })();
"""

if "function openOnboardingWizard()" not in content:
    content = content.replace("</script>", onboarding_js + "\n    </script>")

with open(ui_path, "w", encoding="utf-8") as f:
    f.write(content)
print(f"Updated {ui_path} ({len(content)} bytes)")

with open(dest_path, "w", encoding="utf-8") as f:
    f.write(content)
print(f"Updated {dest_path} ({len(dest_path)} bytes)")

