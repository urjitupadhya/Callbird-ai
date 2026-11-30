#!/usr/bin/env python3
"""
Convert #pane-onboarding into a true whole-tab full-screen split workspace
(eliminating the narrow 820px centered box look) and remove the dead duplicate
#onboarding-wizard-modal block at the bottom of the file.
"""

import re
import subprocess
import tempfile
import os

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html",
]

FULL_TAB_ONBOARDING_HTML = """        <!-- MODE: FULL-TAB GUIDED ONBOARDING (Whole-Tab Enterprise Setup Workspace) -->
        <div class="studio-mode-pane" id="pane-onboarding" style="display: none; padding: 0; width: 100%;">
            <div style="width: 100%; max-width: none; min-height: calc(100vh - 110px); background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; box-shadow: var(--card-shadow); display: flex; flex-direction: column; overflow: hidden;">
                
                <!-- Full-Width Header -->
                <div class="onboarding-header" style="padding: 20px 28px; border-bottom: 1px solid var(--border); background: var(--bg-card); display: flex; justify-content: space-between; align-items: center;">
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <div style="width: 42px; height: 42px; border-radius: 10px; background: rgba(2, 132, 199, 0.12); display: flex; align-items: center; justify-content: center; font-size: 1.35rem;">✨</div>
                        <div>
                            <h2 style="font-size: 1.25rem; font-weight: 800; color: var(--text-main); margin: 0;">Make Callbird AI Work for Your Organization</h2>
                            <p style="font-size: 0.8rem; color: var(--text-muted); margin: 2px 0 0 0;">14-Day Free Enterprise Trial · Full Telephony, 7-Node LangGraph &amp; AST Policy Core Active</p>
                        </div>
                    </div>
                    <button type="button" onclick="closeOnboardingWizard()" style="background: var(--bg-card-subtle); border: 1px solid var(--border); border-radius: 8px; padding: 7px 14px; font-size: 0.78rem; font-weight: 700; cursor: pointer; color: var(--text-main);">
                        Skip to Home →
                    </button>
                </div>

                <!-- Steps Progress Bar -->
                <div class="onboarding-steps-bar" style="padding: 12px 28px; background: var(--bg-card-subtle); border-bottom: 1px solid var(--border);">
                    <div class="onboarding-step-indicator active" id="ob-bar-1" title="Step 1: Organization"></div>
                    <div class="onboarding-step-indicator" id="ob-bar-2" title="Step 2: Knowledge Base"></div>
                    <div class="onboarding-step-indicator" id="ob-bar-3" title="Step 3: Voice Persona"></div>
                    <div class="onboarding-step-indicator" id="ob-bar-4" title="Step 4: Safety Guardrails"></div>
                    <div class="onboarding-step-indicator" id="ob-bar-5" title="Step 5: Live Test"></div>
                </div>

                <!-- Two-Column Whole-Tab Workspace -->
                <div style="display: flex; flex: 1; flex-wrap: wrap;">
                    <!-- Left Step Navigation Rail -->
                    <aside style="width: 280px; border-right: 1px solid var(--border); background: var(--bg-card-subtle); padding: 24px 16px; display: flex; flex-direction: column; justify-content: space-between; flex-shrink: 0;">
                        <div style="display: flex; flex-direction: column; gap: 6px;">
                            <div style="font-size: 0.7rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-muted); padding: 0 10px 8px 10px;">Setup Roadmap</div>
                            <button type="button" id="ob-nav-1" onclick="goToOnboardingStep(1)" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 11px 12px; border-radius: 8px; border: 1px solid rgba(2,132,199,0.28); background: var(--bg-card); color: var(--text-main); font-size: 0.83rem; font-weight: 700; cursor: pointer;">
                                <span style="width: 22px; height: 22px; border-radius: 999px; background: #0284c7; color: #fff; font-size: 0.72rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">1</span>
                                <span>Organization Profile</span>
                            </button>
                            <button type="button" id="ob-nav-2" onclick="goToOnboardingStep(2)" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 11px 12px; border-radius: 8px; border: 1px solid transparent; background: transparent; color: var(--text-muted); font-size: 0.83rem; font-weight: 600; cursor: pointer;">
                                <span style="width: 22px; height: 22px; border-radius: 999px; background: var(--border); color: var(--text-main); font-size: 0.72rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">2</span>
                                <span>Knowledge Base (RAG)</span>
                            </button>
                            <button type="button" id="ob-nav-3" onclick="goToOnboardingStep(3)" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 11px 12px; border-radius: 8px; border: 1px solid transparent; background: transparent; color: var(--text-muted); font-size: 0.83rem; font-weight: 600; cursor: pointer;">
                                <span style="width: 22px; height: 22px; border-radius: 999px; background: var(--border); color: var(--text-main); font-size: 0.72rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">3</span>
                                <span>AI Brand Voice</span>
                            </button>
                            <button type="button" id="ob-nav-4" onclick="goToOnboardingStep(4)" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 11px 12px; border-radius: 8px; border: 1px solid transparent; background: transparent; color: var(--text-muted); font-size: 0.83rem; font-weight: 600; cursor: pointer;">
                                <span style="width: 22px; height: 22px; border-radius: 999px; background: var(--border); color: var(--text-main); font-size: 0.72rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">4</span>
                                <span>AST Safety Guardrails</span>
                            </button>
                            <button type="button" id="ob-nav-5" onclick="goToOnboardingStep(5)" style="display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 11px 12px; border-radius: 8px; border: 1px solid transparent; background: transparent; color: var(--text-muted); font-size: 0.83rem; font-weight: 600; cursor: pointer;">
                                <span style="width: 22px; height: 22px; border-radius: 999px; background: var(--border); color: var(--text-main); font-size: 0.72rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0;">5</span>
                                <span>Review &amp; Launch Call</span>
                            </button>
                        </div>

                        <div style="background: var(--bg-card); border: 1px solid var(--border); border-radius: 10px; padding: 14px; margin-top: 24px;">
                            <div style="font-size: 0.72rem; font-weight: 800; color: #0284c7; margin-bottom: 4px;">🛡️ Outside-the-Prompt Vault</div>
                            <div style="font-size: 0.72rem; color: var(--text-muted); line-height: 1.45;">
                                Every policy bound configured here runs in deterministic Python AST outside LLM context, sealed by SHA-256 Merkle audit hashes.
                            </div>
                        </div>
                    </aside>

                    <!-- Right Spacious Step Content -->
                    <div class="onboarding-body" style="flex: 1; min-width: 320px; padding: 32px 40px; max-height: none; overflow-y: visible;">
                        <!-- STEP 1: Organization Profile -->
                        <div class="onboarding-step-pane active" id="ob-pane-1">
                            <h3 style="font-size: 1.2rem; font-weight: 800; color: var(--text-main); margin-bottom: 6px;">Step 1: Your Organization Profile</h3>
                            <p style="font-size: 0.86rem; color: var(--text-muted); margin-bottom: 24px;">Tell us about your company so Callbird configures domain-specific conversation models and routing defaults.</p>

                            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px;">
                                <div style="grid-column: 1 / -1;">
                                    <label style="display: block; font-size: 0.78rem; font-weight: 700; color: var(--text-main); margin-bottom: 8px;">Organization / Company Name</label>
                                    <input type="text" id="ob-org-name" class="text-input" placeholder="e.g. Acme Health Clinic, Horizon Logistics, Vertex ERP" value="Acme Corporation" style="width: 100%; padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg-input); color: var(--text-main); font-size: 0.9rem;" />
                                </div>

                                <div>
                                    <label style="display: block; font-size: 0.78rem; font-weight: 700; color: var(--text-main); margin-bottom: 8px;">Primary Industry / Domain</label>
                                    <select id="ob-org-industry" style="width: 100%; padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.9rem; background: var(--bg-input); color: var(--text-main);">
                                        <option value="automotive">🚗 Automotive &amp; Connected Fleet Service</option>
                                        <option value="healthcare">🏥 Healthcare, Clinics &amp; Patient Triage</option>
                                        <option value="finance">💼 Enterprise ERP, Billing &amp; Finance</option>
                                        <option value="logistics">📦 Logistics, Cargo &amp; Cold-Chain Dispatch</option>
                                        <option value="ecommerce">🛍️ E-Commerce, Retail Orders &amp; Returns</option>
                                        <option value="custom">🏢 Custom Enterprise Services</option>
                                    </select>
                                </div>

                                <div>
                                    <label style="display: block; font-size: 0.78rem; font-weight: 700; color: var(--text-main); margin-bottom: 8px;">Primary Operating Dialect &amp; Language</label>
                                    <select id="ob-org-lang" style="width: 100%; padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.9rem; background: var(--bg-input); color: var(--text-main);">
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
                            <h3 style="font-size: 1.2rem; font-weight: 800; color: var(--text-main); margin-bottom: 6px;">Step 2: Train Agent on Your Knowledge Base</h3>
                            <p style="font-size: 0.86rem; color: var(--text-muted); margin-bottom: 24px;">Paste standard operating procedures, operating hours, refund rules, or FAQs. The agent grounds all spoken responses strictly on this data.</p>

                            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 18px;">
                                <div>
                                    <label style="display: block; font-size: 0.78rem; font-weight: 700; color: var(--text-main); margin-bottom: 8px;">Document Title</label>
                                    <input type="text" id="ob-kb-title" class="text-input" placeholder="e.g. Standard Operating Procedure &amp; Service Hours" value="Customer Support Policy &amp; Hours" style="width: 100%; padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg-input); color: var(--text-main); font-size: 0.9rem;" />
                                </div>

                                <div>
                                    <label style="display: block; font-size: 0.78rem; font-weight: 700; color: var(--text-main); margin-bottom: 8px;">Reference Document ID</label>
                                    <input type="text" id="ob-kb-id" class="text-input" placeholder="e.g. KB-ACME-001" value="KB-ACME-SOP-001" style="width: 100%; padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg-input); color: var(--text-main); font-size: 0.9rem; font-family: var(--font-mono);" />
                                </div>

                                <div style="grid-column: 1 / -1;">
                                    <label style="display: block; font-size: 0.78rem; font-weight: 700; color: var(--text-main); margin-bottom: 8px;">Knowledge Content / Policy Guidelines</label>
                                    <textarea id="ob-kb-content" rows="6" style="width: 100%; padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); font-size: 0.86rem; background: var(--bg-input); color: var(--text-main); line-height: 1.5;">Our service center and customer support desks are open Monday through Friday from 8:00 AM to 6:00 PM, and Saturdays from 9:00 AM to 4:00 PM (closed on Sundays). Standard payment terms follow Net-30 invoicing. Emergency support is available 24/7 with zero waiting time.</textarea>
                                </div>
                            </div>
                        </div>

                        <!-- STEP 3: Voice Selection -->
                        <div class="onboarding-step-pane" id="ob-pane-3">
                            <h3 style="font-size: 1.2rem; font-weight: 800; color: var(--text-main); margin-bottom: 6px;">Step 3: Select Your AI Brand Voice</h3>
                            <p style="font-size: 0.86rem; color: var(--text-muted); margin-bottom: 24px;">Each persona is bound to an acoustic signature calibrated for telephone networks (8kHz telephony / 24kHz wideband).</p>

                            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px;" id="ob-voice-grid">
                                <div class="voice-card-select selected" onclick="selectObVoice(this, 'priya')" data-voice="priya">
                                    <div style="display: flex; align-items: center; justify-content: space-between; gap: 10px;">
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.9rem; color: var(--text-main);">🇮🇳 Priya (प्रिया) · Sarvam Bulbul v3</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">Hindi &amp; Indian English Bilingual · Natural Accent</div>
                                        </div>
                                        <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('priya', 'नमस्ते! मैं प्रिया हूँ, आपकी कॉलबर्ड सपोर्ट सहायक।')" style="padding: 6px 12px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; background: var(--accent-primary); color: #fff; border: none; cursor: pointer; shrink: 0;">▶ Sample</button>
                                    </div>
                                </div>

                                <div class="voice-card-select" onclick="selectObVoice(this, 'rachel')" data-voice="rachel">
                                    <div style="display: flex; align-items: center; justify-content: space-between; gap: 10px;">
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.9rem; color: var(--text-main);">🇺🇸 Rachel · ElevenLabs Turbo</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">US English · Warm &amp; Empathetic Concierge</div>
                                        </div>
                                        <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('rachel', 'Hello! Thanks for calling Callbird. How can I assist with your account today?')" style="padding: 6px 12px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; background: var(--bg-card-subtle); color: var(--text-main); border: 1px solid var(--border); cursor: pointer;">▶ Sample</button>
                                    </div>
                                </div>

                                <div class="voice-card-select" onclick="selectObVoice(this, 'marcus')" data-voice="marcus">
                                    <div style="display: flex; align-items: center; justify-content: space-between; gap: 10px;">
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.9rem; color: var(--text-main);">🇬🇧 Marcus · Executive Desk</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">British English (EN-GB) · Deep Baritone</div>
                                        </div>
                                        <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('marcus', 'Good day. Marcus speaking from executive desk support.')" style="padding: 6px 12px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; background: var(--bg-card-subtle); color: var(--text-main); border: 1px solid var(--border); cursor: pointer;">▶ Sample</button>
                                    </div>
                                </div>

                                <div class="voice-card-select" onclick="selectObVoice(this, 'adam')" data-voice="adam">
                                    <div style="display: flex; align-items: center; justify-content: space-between; gap: 10px;">
                                        <div>
                                            <div style="font-weight: 700; font-size: 0.9rem; color: var(--text-main);">🇺🇸 Adam · Claims &amp; Warranty</div>
                                            <div style="font-size: 0.76rem; color: var(--text-muted); margin-top: 2px;">English (US) · Crisp &amp; Authoritative</div>
                                        </div>
                                        <button type="button" onclick="event.stopPropagation(); playVoiceSampleText('adam', 'I have verified your account records against verified policy terms.')" style="padding: 6px 12px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; background: var(--bg-card-subtle); color: var(--text-main); border: 1px solid var(--border); cursor: pointer;">▶ Sample</button>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- STEP 4: Guardrails -->
                        <div class="onboarding-step-pane" id="ob-pane-4">
                            <h3 style="font-size: 1.2rem; font-weight: 800; color: var(--text-main); margin-bottom: 6px;">Step 4: Configure Deterministic AST Guardrails</h3>
                            <p style="font-size: 0.86rem; color: var(--text-muted); margin-bottom: 24px;">Zero-Trust Principle: Invariants are evaluated strictly in Python AST code outside model prompts.</p>

                            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 18px;">
                                <div style="background: var(--bg-card-subtle); padding: 20px; border-radius: 12px; border: 1px solid var(--border);">
                                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                                        <label style="font-size: 0.86rem; font-weight: 700; color: var(--text-main);">Autonomous Spend / Refund Ceiling</label>
                                        <span id="ob-ceiling-label" style="font-family: var(--font-mono); font-size: 0.95rem; font-weight: 800; color: #0284c7;">$250.00</span>
                                    </div>
                                    <input type="range" id="ob-ceiling-slider" min="50" max="1000" step="25" value="250" oninput="document.getElementById('ob-ceiling-label').textContent = '$' + this.value + '.00'" style="width: 100%; accent-color: #0284c7;" />
                                    <p style="font-size: 0.76rem; color: var(--text-muted); margin-top: 8px;">Actions under this threshold execute autonomously. Higher amounts pause the 7-node LangGraph pipeline for supervisor sign-off.</p>
                                </div>

                                <div style="background: var(--bg-card-subtle); padding: 20px; border-radius: 12px; border: 1px solid var(--border);">
                                    <div style="font-size: 0.86rem; font-weight: 700; color: var(--text-main); margin-bottom: 6px;">Supervisor Escalation Desk</div>
                                    <p style="font-size: 0.76rem; color: var(--text-muted); margin-bottom: 10px;">Target routing queue when intent is unverified or customer requests a human operator:</p>
                                    <input type="text" id="ob-escalate-queue" class="text-input" value="executive_support_desk" style="width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg-input); color: var(--text-main); font-size: 0.84rem; font-family: var(--font-mono);" />
                                </div>
                            </div>
                        </div>

                        <!-- STEP 5: Live Test & Launch -->
                        <div class="onboarding-step-pane" id="ob-pane-5">
                            <h3 style="font-size: 1.2rem; font-weight: 800; color: var(--text-main); margin-bottom: 6px;">Step 5: Review &amp; Activate 14-Day Free Trial</h3>
                            <p style="font-size: 0.86rem; color: var(--text-muted); margin-bottom: 24px;">Your agent is now tailored for your organization. Launch directly into the Full-Tab Simulator to place a live test call.</p>

                            <div style="background: var(--bg-card-subtle); border: 1px solid var(--border); border-radius: 12px; padding: 20px; margin-bottom: 24px; font-size: 0.86rem; display: flex; flex-direction: column; gap: 10px;">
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
                                    <span id="ob-summary-voice" style="font-weight: 700; color: #0284c7;">Priya (Sarvam Bulbul v3)</span>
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

                            <div style="padding: 4px 0;">
                                <button type="button" onclick="launchTrialAndTestCall()" style="background: #0c3547; color: #fff; border: none; padding: 14px 30px; border-radius: 9999px; font-weight: 800; font-size: 0.95rem; cursor: pointer; box-shadow: 0 4px 16px rgba(2, 132, 199, 0.35);">
                                    🚀 Launch 14-Day Free Trial &amp; Open Full-Tab Simulator →
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Anchored Full-Width Footer -->
                <div class="onboarding-footer" style="padding: 16px 28px; border-top: 1px solid var(--border); background: var(--bg-card-subtle); display: flex; justify-content: space-between; align-items: center;">
                    <button type="button" id="ob-btn-back" onclick="prevOnboardingStep()" style="background: var(--bg-card); border: 1px solid var(--border); padding: 9px 18px; border-radius: 8px; font-size: 0.82rem; font-weight: 600; color: var(--text-main); cursor: pointer; visibility: hidden;">
                        ← Back
                    </button>
                    <div style="font-size: 0.76rem; color: var(--text-muted); font-family: var(--font-mono);" id="ob-step-indicator-text">
                        Step 1 of 5
                    </div>
                    <button type="button" id="ob-btn-next" onclick="nextOnboardingStep()" style="background: #0c3547; color: #fff; border: none; padding: 9px 22px; border-radius: 8px; font-size: 0.82rem; font-weight: 700; cursor: pointer;">
                        Next Step →
                    </button>
                </div>
            </div>
        </div>"""


for path in FILES:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    # 1. Replace #pane-onboarding block up to <!-- MODE: FULL-TAB VIRTUAL PHONE SIMULATOR
    ob_pat = re.compile(
        r'<!-- MODE: FULL-TAB GUIDED ONBOARDING[\s\S]*?(?=\n\s*<!-- MODE: FULL-TAB VIRTUAL PHONE SIMULATOR)'
    )
    assert ob_pat.search(text), f"Missing #pane-onboarding block in {path}"
    text = ob_pat.sub(FULL_TAB_ONBOARDING_HTML + "\n", text, count=1)

    # 2. Remove dead duplicate #onboarding-wizard-modal block before Theme Customizer Modal
    dead_ob_modal = re.compile(
        r'<!-- 14-Day Free Enterprise Trial Guided Onboarding Modal -->\s*<div id="onboarding-wizard-modal"[\s\S]*?(?=\s*<!-- Theme & Appearance Customizer Modal -->)'
    )
    if dead_ob_modal.search(text):
        text = dead_ob_modal.sub("", text, count=1)

    # 3. Also add goToOnboardingStep + left-rail active state sync inside updateOnboardingUI()
    if "function goToOnboardingStep" not in text:
        helper_js = """    function goToOnboardingStep(step) {
        if (step >= 1 && step <= 5) {
            currentObStep = step;
            updateOnboardingUI();
        }
    }\n\n"""
        text = text.replace("    function nextOnboardingStep()", helper_js + "    function nextOnboardingStep()")

    rail_sync = """        for (let i = 1; i <= 5; i++) {
            const pane = document.getElementById('ob-pane-' + i);
            const bar = document.getElementById('ob-bar-' + i);
            const navBtn = document.getElementById('ob-nav-' + i);
            if (pane) pane.classList.toggle('active', i === currentObStep);
            if (bar) {
                bar.classList.toggle('active', i === currentObStep);
                bar.classList.toggle('complete', i < currentObStep);
            }
            if (navBtn) {
                const badge = navBtn.querySelector('span');
                if (i === currentObStep) {
                    navBtn.style.background = 'var(--bg-card)';
                    navBtn.style.borderColor = 'rgba(2, 132, 199, 0.35)';
                    navBtn.style.color = 'var(--text-main)';
                    navBtn.style.fontWeight = '700';
                    if (badge) { badge.style.background = '#0284c7'; badge.style.color = '#fff'; }
                } else {
                    navBtn.style.background = 'transparent';
                    navBtn.style.borderColor = 'transparent';
                    navBtn.style.color = 'var(--text-muted)';
                    navBtn.style.fontWeight = '600';
                    if (badge) { badge.style.background = 'var(--border)'; badge.style.color = 'var(--text-main)'; }
                }
            }
        }"""

    old_loop = re.compile(
        r'for \(let i = 1; i <= 5; i\+\+\) \{\s*const pane = document\.getElementById\(\'ob-pane-\' \+ i\);[\s\S]*?bar\.classList\.toggle\(\'complete\', i < currentObStep\);\s*\}\s*\}'
    )
    assert old_loop.search(text), f"Missing updateOnboardingUI loop in {path}"
    text = old_loop.sub(rail_sync, text, count=1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

    # Verify zero duplicate ob-* IDs and zero JS syntax errors
    assert text.count('id="ob-pane-1"') == 1, f"Duplicate ob-pane-1 in {path}"
    scripts = re.findall(r'<script[^>]*>([\s\S]*?)<\/script>', text)
    for idx, s in enumerate(scripts):
        if not s.strip(): continue
        tmp = os.path.join(tempfile.gettempdir(), f'ob_chk_{os.path.basename(path)}_{idx}.js')
        with open(tmp, 'w', encoding='utf-8') as tf: tf.write(s)
        p = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
    print(f"Updated & verified {path}")

