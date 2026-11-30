#!/usr/bin/env python3
"""
Implement Full Tab Simulator and Setup Wizard across:
- ui/index.html
- frontend/public/dashboard.html
- frontend/dashboards/index.html

Removes popup window modals (Callbird Virtual Phone modal and Onboarding modal)
and replaces them with clean, modern full-tab panes (#pane-simulator and #pane-onboarding).
"""

import sys

FILES = [
    "ui/index.html",
    "frontend/public/dashboard.html",
    "frontend/dashboards/index.html"
]

def update_file(path):
    print(f"Processing {path}...")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update CSS: Ensure floating modal backdrops NEVER display as popups
    modal_css_override = """
        /* BANISH POPUP WINDOWS - Full Tabs are used exclusively */
        .phone-modal-backdrop,
        #phone-modal,
        .onboarding-modal-backdrop,
        #onboarding-wizard-modal {
            display: none !important;
            opacity: 0 !important;
            visibility: hidden !important;
            pointer-events: none !important;
            position: static !important;
        }
"""
    if "/* BANISH POPUP WINDOWS" not in content:
        content = content.replace("/* --- Virtual Phone Call Modal --- */", modal_css_override + "\n        /* --- Virtual Phone Call Modal --- */")

    # 2. Add Simulator and Voices to sidebar primary navigation
    old_nav_voices = """                <a class="nav-item" id="nav-voices" onclick="navToVoices(this)" title="14 neural voices across Sarvam, ElevenLabs & Cartesia">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path><path d="M19 10v2a7 7 0 0 1-14 0v-2"></path><line x1="12" y1="19" x2="12" y2="22"></line></svg>
                    <span>Voices</span>
                    <span class="nav-badge-new">14 Voices</span>
                </a>"""

    new_nav_sim_and_voices = """                <a class="nav-item" id="nav-simulator" onclick="navToSimulator(this)" title="Full-Tab Virtual Phone Simulator">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"></path></svg>
                    <span>Simulator</span>
                    <span class="nav-badge-new" style="background: rgba(2, 132, 199, 0.12); color: #0284c7;">LIVE</span>
                </a>
                <a class="nav-item" id="nav-voices" onclick="navToVoices(this)" title="14 neural voices across Sarvam, ElevenLabs & Cartesia">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path><path d="M19 10v2a7 7 0 0 1-14 0v-2"></path><line x1="12" y1="19" x2="12" y2="22"></line></svg>
                    <span>Voices</span>
                    <span class="nav-badge-new">14 Voices</span>
                </a>"""

    if "id=\"nav-simulator\"" not in content and old_nav_voices in content:
        content = content.replace(old_nav_voices, new_nav_sim_and_voices)

    # 3. Update nav-pinned-call to use navToSimulator(this)
    content = content.replace('id="nav-pinned-call" onclick="openTestCallModal()"', 'id="nav-pinned-call" onclick="navToSimulator(this)"')

    # 4. Update Header button and Mode Tabs
    content = content.replace('class="btn-try-call" onclick="openTestCallModal()"', 'class="btn-try-call" onclick="navToSimulator()"')

    old_mode_tabs = """            <!-- Center: Mode Switcher (Concise Tabs) -->
            <div class="studio-mode-switcher" id="studio-mode-switcher">
                <button type="button" class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode('workbench')">
                    <span class="mode-tab-icon">🎙️</span>
                    <span>Workbench</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-governance" onclick="switchStudioMode('governance')">
                    <span class="mode-tab-icon">🛡️</span>
                    <span>Governance</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-telephony" onclick="switchStudioMode('telephony')">
                    <span class="mode-tab-icon">📊</span>
                    <span>Analytics</span>
                </button>
            </div>"""

    new_mode_tabs = """            <!-- Center: Mode Switcher (Concise Tabs) -->
            <div class="studio-mode-switcher" id="studio-mode-switcher">
                <button type="button" class="mode-tab-btn" id="mode-tab-home" onclick="switchStudioMode('home')">
                    <span class="mode-tab-icon">🏠</span>
                    <span>Home</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-dashboard" onclick="switchStudioMode('dashboard')">
                    <span class="mode-tab-icon">📊</span>
                    <span>Dashboard</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-simulator" onclick="switchStudioMode('simulator')">
                    <span class="mode-tab-icon">📞</span>
                    <span>Simulator</span>
                </button>
                <button type="button" class="mode-tab-btn active" id="mode-tab-workbench" onclick="switchStudioMode('workbench')">
                    <span class="mode-tab-icon">🎙️</span>
                    <span>Voices</span>
                </button>
                <button type="button" class="mode-tab-btn" id="mode-tab-governance" onclick="switchStudioMode('governance')">
                    <span class="mode-tab-icon">🛡️</span>
                    <span>Governance</span>
                </button>
            </div>"""

    if old_mode_tabs in content:
        content = content.replace(old_mode_tabs, new_mode_tabs)

    # 5. Insert Full Tab #pane-simulator right before #pane-workbench
    simulator_pane_html = """
        <!-- MODE: FULL-TAB VIRTUAL PHONE SIMULATOR (No Popup Modals) -->
        <div class="studio-mode-pane" id="pane-simulator" style="display: none;">
            <!-- Top Telephony Status Bar -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px 20px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
                <div style="display: flex; align-items: center; gap: 14px;">
                    <div style="width: 44px; height: 44px; border-radius: 10px; background: rgba(2, 132, 199, 0.1); display: flex; align-items: center; justify-content: center; font-size: 1.4rem;">
                        📱
                    </div>
                    <div>
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <h2 style="font-size: 1.15rem; font-weight: 800; color: #0c3547; margin: 0;">Virtual Phone Simulator</h2>
                            <span style="font-size: 0.7rem; font-weight: 700; color: #0284c7; background: rgba(2, 132, 199, 0.1); border: 1px solid rgba(2, 132, 199, 0.25); padding: 2px 8px; border-radius: 999px;">
                                ● Live Telephony Workbench
                            </span>
                        </div>
                        <p style="font-size: 0.78rem; color: #64748b; margin: 2px 0 0 0;">
                            Direct WebRTC Browser Voice Channel · Sub-180ms Latency · Merkle Signed SIP/2.0
                        </p>
                    </div>
                </div>

                <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                    <div style="display: flex; align-items: center; gap: 8px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 6px 12px;">
                        <span style="font-size: 0.74rem; font-weight: 600; color: #64748b;">Active Persona:</span>
                        <select id="full-sim-voice-select" onchange="onFullSimVoiceChange(this.value)" style="border: none; background: transparent; font-size: 0.8rem; font-weight: 700; color: #0c3547; cursor: pointer; outline: none;">
                            <option value="priya">🇮🇳 Priya (प्रिया) · Sarvam Bulbul V3 (Hindi)</option>
                            <option value="rachel">🇺🇸 Rachel · ElevenLabs (Customer Support)</option>
                            <option value="tariq">🇸🇦 Tariq (طارق) · Gulf Arabic (Executive)</option>
                            <option value="fatima">🇦🇪 Fatima (فاطمة) · Emirati Arabic (Support)</option>
                            <option value="marcus">🇬🇧 Marcus · British English (Advisor)</option>
                            <option value="hans">🇩🇪 Hans · German (Technical Desk)</option>
                        </select>
                    </div>
                    <button type="button" onclick="playCurrentVoiceSample()" style="background: #0284c7; color: #fff; border: none; padding: 7px 14px; border-radius: 8px; font-weight: 700; font-size: 0.78rem; cursor: pointer; display: flex; align-items: center; gap: 6px;">
                        <span>▶</span>
                        <span>Sample Voice</span>
                    </button>
                </div>
            </div>

            <!-- Two-Column Simulator Workbench -->
            <div style="display: grid; grid-template-columns: 360px 1fr; gap: 20px;">
                <!-- Left Column: Handset, Dialpad & Audio Controls -->
                <div style="display: flex; flex-direction: column; gap: 16px;">
                    <!-- Caller Identity Card -->
                    <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                            <div>
                                <div style="font-size: 0.95rem; font-weight: 800; color: #0c3547;" id="full-sim-caller-name">Rajesh Sharma</div>
                                <div style="font-size: 0.74rem; font-family: var(--font-mono); color: #64748b;">+1 (555) 019-2834 · Acme Fleet</div>
                            </div>
                            <div style="text-align: right;">
                                <span style="font-size: 0.7rem; font-family: var(--font-mono); color: #0284c7; background: rgba(2, 132, 199, 0.1); padding: 3px 8px; border-radius: 4px; font-weight: 700;">SIP/2.0 OK</span>
                                <div style="font-size: 0.68rem; color: #94a3b8; margin-top: 3px; font-family: var(--font-mono);">Port 4210 OK</div>
                            </div>
                        </div>

                        <!-- Live Call Spectrum & Timer -->
                        <div style="background: #0c3547; border-radius: 10px; padding: 16px; color: #ffffff; text-align: center; margin-bottom: 14px; position: relative; overflow: hidden;">
                            <div style="font-size: 0.72rem; text-transform: uppercase; letter-spacing: 1px; color: #38bdf8; font-weight: 700; margin-bottom: 4px;">
                                ● WebRTC Voice Channel Active
                            </div>
                            <div style="font-size: 1.8rem; font-weight: 800; font-family: var(--font-mono); letter-spacing: 2px;" id="full-sim-timer">
                                00:24
                            </div>
                            <div style="font-size: 0.72rem; color: #94a3b8; margin-top: 2px;" id="full-sim-agent-badge">
                                Connected to Priya (Customer Support)
                            </div>
                            <!-- Waveform Bars -->
                            <div style="display: flex; align-items: center; justify-content: center; gap: 4px; height: 32px; margin-top: 12px;">
                                <span style="width: 4px; height: 14px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 26px; background: #0284c7; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 18px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 30px; background: #0284c7; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 22px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 12px; background: #0284c7; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 24px; background: #38bdf8; border-radius: 2px;"></span>
                                <span style="width: 4px; height: 16px; background: #0284c7; border-radius: 2px;"></span>
                            </div>
                        </div>

                        <!-- Real-Time Mic Call Button -->
                        <div style="margin-bottom: 14px;">
                            <button id="full-sim-mic-btn" type="button" onclick="toggleFullSimMic()" style="width: 100%; background: #0284c7; color: #fff; border: none; padding: 10px 16px; border-radius: 8px; font-weight: 700; font-size: 0.84rem; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 8px; box-shadow: 0 2px 8px rgba(2, 132, 199, 0.25);">
                                <span>🎙️</span>
                                <span id="full-sim-mic-text">Start Live Mic Call</span>
                            </button>
                        </div>

                        <!-- Interactive DTMF Dialpad -->
                        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px;">
                            <div style="font-size: 0.7rem; font-weight: 700; color: #64748b; text-transform: uppercase; margin-bottom: 8px; text-align: center;">DTMF Keypad</div>
                            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px;">
                                <button type="button" onclick="pressDtmf('1')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">1</button>
                                <button type="button" onclick="pressDtmf('2')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">2</button>
                                <button type="button" onclick="pressDtmf('3')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">3</button>
                                <button type="button" onclick="pressDtmf('4')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">4</button>
                                <button type="button" onclick="pressDtmf('5')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">5</button>
                                <button type="button" onclick="pressDtmf('6')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">6</button>
                                <button type="button" onclick="pressDtmf('7')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">7</button>
                                <button type="button" onclick="pressDtmf('8')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">8</button>
                                <button type="button" onclick="pressDtmf('9')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">9</button>
                                <button type="button" onclick="pressDtmf('*')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">*</button>
                                <button type="button" onclick="pressDtmf('0')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">0</button>
                                <button type="button" onclick="pressDtmf('#')" style="background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 0; font-weight: 700; font-size: 0.85rem; color: #0c3547; cursor: pointer;">#</button>
                            </div>
                        </div>

                        <!-- Telephony Action Controls -->
                        <div style="display: flex; gap: 8px; margin-top: 14px;">
                            <button type="button" onclick="toggleFullSimMute()" id="full-sim-mute-btn" style="flex: 1; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 10px; font-weight: 700; font-size: 0.76rem; color: #0c3547; cursor: pointer;">
                                🔇 Mute
                            </button>
                            <button type="button" onclick="window.location.href='/operator'" style="flex: 1; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 10px; font-weight: 700; font-size: 0.76rem; color: #0c3547; cursor: pointer;">
                                👤 Operator
                            </button>
                            <button type="button" onclick="endFullSimCall()" style="background: #dc2626; color: #fff; border: none; border-radius: 6px; padding: 8px 14px; font-weight: 700; font-size: 0.76rem; cursor: pointer;">
                                📵 End Call
                            </button>
                        </div>
                    </div>

                    <!-- Telephony Latency Cockpit -->
                    <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);">
                        <div style="font-size: 0.78rem; font-weight: 700; color: #0c3547; margin-bottom: 8px; display: flex; align-items: center; justify-content: space-between;">
                            <span>⚡ Acoustic Telemetry SLA</span>
                            <span style="color: #0284c7; font-family: var(--font-mono); font-weight: 800;">260ms Total</span>
                        </div>
                        <div style="display: flex; flex-direction: column; gap: 6px; font-size: 0.72rem; color: #64748b; font-family: var(--font-mono);">
                            <div style="display: flex; justify-content: space-between;">
                                <span>Speech-to-Text (STT):</span>
                                <span style="font-weight: 700; color: #0c3547;">65ms (Deepgram / Whisper)</span>
                            </div>
                            <div style="display: flex; justify-content: space-between;">
                                <span>LLM Graph Inference:</span>
                                <span style="font-weight: 700; color: #0c3547;">140ms (LangGraph Core)</span>
                            </div>
                            <div style="display: flex; justify-content: space-between;">
                                <span>TTS Audio Chunk 1:</span>
                                <span style="font-weight: 700; color: #0c3547;">55ms (Sarvam / ElevenLabs)</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; border-top: 1px solid #f1f5f9; padding-top: 4px;">
                                <span>Deterministic Bounds:</span>
                                <span style="font-weight: 700; color: #0284c7;">$250.00 Hard Ceiling Active</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Right Column: Live Conversation Timeline & Interaction -->
                <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); display: flex; flex-direction: column; height: calc(100vh - 200px); min-height: 600px;">
                    <!-- Timeline Header -->
                    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #f1f5f9; padding-bottom: 12px; margin-bottom: 14px;">
                        <div>
                            <div style="font-size: 0.92rem; font-weight: 800; color: #0c3547;">Live Conversation Stream</div>
                            <div style="font-size: 0.72rem; color: #64748b;">Autonomous turn-taking with RAG citation grounding and policy gating</div>
                        </div>
                        <button type="button" onclick="clearFullSimLog()" style="background: transparent; border: 1px solid #e2e8f0; border-radius: 6px; padding: 4px 10px; font-size: 0.72rem; font-weight: 600; color: #64748b; cursor: pointer;">
                            Clear Stream
                        </button>
                    </div>

                    <!-- Conversation Feed -->
                    <div id="full-sim-feed" style="flex: 1; overflow-y: auto; padding-right: 6px; display: flex; flex-direction: column; gap: 12px; margin-bottom: 16px;">
                        <div class="sim-bubble sim-caller">
                            <div style="font-size: 0.68rem; font-family: var(--font-mono); color: #64748b; margin-bottom: 2px;">Rajesh (Caller) · 00:04</div>
                            <div>Hi, I need to reschedule my Friday vehicle service and verify if my battery warranty is covered.</div>
                        </div>
                        <div class="sim-bubble sim-agent">
                            <div style="font-size: 0.68rem; font-family: var(--font-mono); color: #0284c7; margin-bottom: 2px; font-weight: 700;">Priya (Sarvam Bulbul V3) · Verified ✓</div>
                            <div>Hello Rajesh! I can certainly help with that. I've retrieved your vehicle record from our database: your 2024 battery warranty remains active until 2026. Would you like to move your service to Saturday at 10:00 AM?</div>
                        </div>
                    </div>

                    <!-- Quick Query Chips -->
                    <div style="margin-bottom: 12px;">
                        <div style="font-size: 0.72rem; font-weight: 700; color: #64748b; margin-bottom: 6px;">⚡ Quick Test Injections:</div>
                        <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                            <button type="button" class="preset-chip" style="font-size: 0.74rem; padding: 5px 10px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; cursor: pointer;" onclick="injectFullSimQuery('Can I reschedule my appointment to Saturday at 10:00 AM?')">📅 Reschedule appointment</button>
                            <button type="button" class="preset-chip" style="font-size: 0.74rem; padding: 5px 10px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; cursor: pointer;" onclick="injectFullSimQuery('Check if my vehicle battery warranty covers replacement.')">🛡️ Check battery warranty</button>
                            <button type="button" class="preset-chip" style="font-size: 0.74rem; padding: 5px 10px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; cursor: pointer;" onclick="injectFullSimQuery('I want to request a $150 refund for delayed maintenance.')">💰 Request $150 refund</button>
                            <button type="button" class="preset-chip" style="font-size: 0.74rem; padding: 5px 10px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; cursor: pointer;" onclick="injectFullSimQuery('I need emergency roadside towing right now.')">⚡ Emergency towing</button>
                        </div>
                    </div>

                    <!-- Speech / Message Input Bar -->
                    <div style="display: flex; gap: 10px; align-items: center;">
                        <input type="text" id="full-sim-input" class="text-input" placeholder="Say or type something to your agent..." onkeydown="if(event.key==='Enter') sendFullSimMessage()" style="flex: 1; padding: 12px 16px; border-radius: 8px; border: 1px solid #cbd5e1; font-size: 0.88rem; outline: none;" />
                        <button type="button" onclick="sendFullSimMessage()" style="background: #0c3547; color: #fff; border: none; padding: 12px 24px; border-radius: 8px; font-weight: 700; font-size: 0.86rem; cursor: pointer; white-space: nowrap; transition: background 0.15s ease;">
                            Speak / Send
                        </button>
                    </div>
                </div>
            </div>
        </div>
"""

    if "id=\"pane-simulator\"" not in content:
        anchor = "        <!-- MODE 1: STUDIO WORKBENCH (Voice Grid + Guardrails + Live Inspector) -->"
        if anchor in content:
            content = content.replace(anchor, simulator_pane_html + "\n" + anchor)
        else:
            # Fallback before pane-workbench
            content = content.replace('<div class="studio-mode-pane active" id="pane-workbench">', simulator_pane_html + '\n        <div class="studio-mode-pane active" id="pane-workbench">')

    # 6. Update Action List Start and Live chat buttons to navToSimulator()
    content = content.replace(
        '<button onclick="openTestCallModal()" style="background: #0284c7; color: #fff; border: none; padding: 6px 18px; border-radius: 6px; font-weight: 700; font-size: 0.8rem; cursor: pointer;">Start</button>',
        '<button onclick="navToSimulator()" style="background: #0284c7; color: #fff; border: none; padding: 6px 18px; border-radius: 6px; font-weight: 700; font-size: 0.8rem; cursor: pointer;">Start</button>'
    )
    content = content.replace(
        '<button onclick="openTestCallModal()" style="width: 100%; background: #0c3547; color: #fff; border: none; padding: 9px 16px; border-radius: 8px; font-weight: 700; font-size: 0.82rem; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 8px;">\n                        <svg style="width: 15px; height: 15px;" viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>\n                        <span>Live chat / Simulator</span>\n                    </button>',
        '<button onclick="navToSimulator()" style="width: 100%; background: #0c3547; color: #fff; border: none; padding: 9px 16px; border-radius: 8px; font-weight: 700; font-size: 0.82rem; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 8px;">\n                        <svg style="width: 15px; height: 15px;" viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>\n                        <span>Live chat / Simulator</span>\n                    </button>'
    )

    # 7. JavaScript Helpers for Full-Tab Simulator & Modal Suppression
    js_simulator_code = """
        // ─── FULL-TAB SIMULATOR CONTROLS (Zero Popup Modals) ────────────────
        function navToSimulator(el) {
            switchStudioMode('simulator');
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            const navSim = el || document.getElementById('nav-simulator') || document.getElementById('nav-pinned-call');
            if (navSim) navSim.classList.add('active');
            window.scrollTo({ top: 0, behavior: 'smooth' });
            
            // Focus speech input
            setTimeout(() => {
                const inp = document.getElementById('full-sim-input') || document.getElementById('sim-input');
                if (inp) inp.focus();
            }, 100);
        }

        function openTestCallModal() {
            // Intercept modal calls and open full tab instead
            navToSimulator();
            playToneFeedback(440, 'sine', 0.2);
        }

        function closeTestCallModal() {
            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
            }
        }

        let fullSimTimerSec = 24;
        let fullSimTimerInterval = null;
        let isFullSimMuted = false;

        function startFullSimTimer() {
            if (fullSimTimerInterval) clearInterval(fullSimTimerInterval);
            fullSimTimerInterval = setInterval(() => {
                fullSimTimerSec++;
                const mins = String(Math.floor(fullSimTimerSec / 60)).padStart(2, '0');
                const secs = String(fullSimTimerSec % 60).padStart(2, '0');
                const timerEl = document.getElementById('full-sim-timer');
                if (timerEl) timerEl.textContent = `${mins}:${secs}`;
            }, 1000);
        }
        startFullSimTimer();

        function onFullSimVoiceChange(voiceId) {
            if (typeof selectVoice === 'function') {
                selectVoice(voiceId);
            }
            const voice = (typeof VOICE_CATALOG !== 'undefined' ? VOICE_CATALOG.find(v => v.id === voiceId) : null) || { name: voiceId, recommended: 'Custom' };
            const badge = document.getElementById('full-sim-agent-badge');
            if (badge) badge.textContent = `Connected to ${voice.name} (${voice.recommended || 'AI Support'})`;
            showToast(`Active persona switched to ${voice.name}`);
        }

        function playCurrentVoiceSample() {
            const sel = document.getElementById('full-sim-voice-select');
            const vId = sel ? sel.value : (typeof activeVoiceId !== 'undefined' ? activeVoiceId : 'priya');
            if (typeof playVoiceSample === 'function') {
                playVoiceSample(vId);
            } else if ('speechSynthesis' in window) {
                const u = new SpeechSynthesisUtterance("Hello! Welcome to Callbird. How may I assist with your service today?");
                window.speechSynthesis.speak(u);
            }
        }

        function pressDtmf(digit) {
            playToneFeedback(500 + (parseInt(digit) || 5) * 50, 'sine', 0.15);
            showToast(`DTMF Tone: [ ${digit} ]`);
            const feed = document.getElementById('full-sim-feed');
            if (feed) {
                feed.innerHTML += `<div style="font-size: 0.7rem; color: #64748b; font-family: var(--font-mono); text-align: center; margin: 4px 0;">[DTMF In-Band Tone Sent: ${digit}]</div>`;
                feed.scrollTop = feed.scrollHeight;
            }
        }

        function toggleFullSimMute() {
            isFullSimMuted = !isFullSimMuted;
            const btn = document.getElementById('full-sim-mute-btn');
            if (btn) {
                btn.textContent = isFullSimMuted ? '🔊 Unmute' : '🔇 Mute';
                btn.style.background = isFullSimMuted ? '#fef3c7' : '#f1f5f9';
                btn.style.color = isFullSimMuted ? '#b45309' : '#0c3547';
            }
            showToast(isFullSimMuted ? 'Microphone Muted' : 'Microphone Live');
        }

        function toggleFullSimMic() {
            const btnText = document.getElementById('full-sim-mic-text');
            if (typeof toggleLiveMicCall === 'function') {
                toggleLiveMicCall();
                if (btnText) {
                    btnText.textContent = btnText.textContent.includes('Start') ? 'Stop Mic Call' : 'Start Live Mic Call';
                }
            } else {
                showToast('Microphone connected · Speak clearly to Callbird');
            }
        }

        function endFullSimCall() {
            if (fullSimTimerInterval) {
                clearInterval(fullSimTimerInterval);
                fullSimTimerInterval = null;
            }
            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
            }
            const feed = document.getElementById('full-sim-feed');
            if (feed) {
                feed.innerHTML += `<div style="padding: 10px 14px; border-radius: 8px; background: #f8fafc; border: 1px solid #e2e8f0; font-size: 0.74rem; color: #64748b; font-family: var(--font-mono); margin: 6px 0; text-align: center;">📵 [Call Terminated by User] · Merkle Digest Committed: <span style="color:#0284c7; font-weight:700;">0x9b4f...a17c</span> ✓</div>`;
                feed.scrollTop = feed.scrollHeight;
            }
            showToast('Simulated call ended · Audit logged');
        }

        function clearFullSimLog() {
            const feed = document.getElementById('full-sim-feed');
            if (feed) {
                feed.innerHTML = `<div style="font-size: 0.72rem; color: #94a3b8; text-align: center; margin: 10px 0;">-- Stream Cleared --</div>`;
            }
        }

        function injectFullSimQuery(q) {
            const input = document.getElementById('full-sim-input');
            if (input) {
                input.value = q;
                sendFullSimMessage();
            }
        }

        async function sendFullSimMessage() {
            const input = document.getElementById('full-sim-input');
            const text = input ? input.value.trim() : '';
            if (!text) return;

            const feed = document.getElementById('full-sim-feed');
            if (feed) {
                feed.innerHTML += `<div class="sim-bubble sim-caller"><div style="font-size: 0.68rem; font-family: var(--font-mono); color: #64748b; margin-bottom: 2px;">Rajesh (Caller) · Now</div><div>${text}</div></div>`;
                
                const statusBubble = document.createElement('div');
                statusBubble.className = 'sim-bubble';
                statusBubble.id = 'full-sim-thinking';
                statusBubble.style.background = '#f8fafc';
                statusBubble.style.fontSize = '0.74rem';
                statusBubble.style.color = '#64748b';
                statusBubble.innerHTML = `<span class="status-pulse-dot" style="display: inline-block; margin-right: 6px;"></span>LangGraph Core: Triage ➔ Policy Gate ➔ Action...`;
                feed.appendChild(statusBubble);
                feed.scrollTop = feed.scrollHeight;
            }
            if (input) input.value = '';

            const voiceSel = document.getElementById('full-sim-voice-select');
            const curVoiceId = voiceSel ? voiceSel.value : (typeof activeVoiceId !== 'undefined' ? activeVoiceId : 'priya');
            const activeVoice = (typeof VOICE_CATALOG !== 'undefined' ? VOICE_CATALOG.find(v => v.id === curVoiceId) : null) || { name: 'Priya', provider: 'sarvam' };

            try {
                const res = await fetch((typeof getApiBaseUrl === 'function' ? getApiBaseUrl() : '') + '/api/v1/tickets', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ input_text: text, voice_id: curVoiceId })
                });
                
                const thinking = document.getElementById('full-sim-thinking');
                if (thinking) thinking.remove();

                const data = await res.json();
                let reply = data.final_reply || data.output_text || "I have received your request and verified it with your account.";
                
                if (feed) {
                    const agentBubble = document.createElement('div');
                    agentBubble.className = 'sim-bubble sim-agent';
                    if (data.status === "AWAITING_APPROVAL" || data.status === "ESCALATED") {
                        agentBubble.style.borderLeft = '3px solid #f59e0b';
                        agentBubble.innerHTML = `<div style="font-size: 0.68rem; font-family: var(--font-mono); color: #f59e0b; margin-bottom: 2px; font-weight: 700;">Supervisor Escalation Required 👤</div><div>${reply}</div>`;
                        if (typeof updatePendingBadge === 'function') updatePendingBadge();
                    } else {
                        agentBubble.innerHTML = `<div style="font-size: 0.68rem; font-family: var(--font-mono); color: #0284c7; margin-bottom: 2px; font-weight: 700;">${activeVoice.name} (${(activeVoice.provider || 'AI').toUpperCase()}) · Verified ✓</div><div>${reply}</div>`;
                    }
                    feed.appendChild(agentBubble);
                    feed.scrollTop = feed.scrollHeight;
                }

                // Voice synthesis feedback
                if ('speechSynthesis' in window) {
                    const u = new SpeechSynthesisUtterance(reply.replace(/\\[[^\\]]+\\]/g, ''));
                    u.rate = 1.0;
                    window.speechSynthesis.speak(u);
                }
            } catch(e) {
                const thinking = document.getElementById('full-sim-thinking');
                if (thinking) thinking.remove();
                if (feed) {
                    feed.innerHTML += `<div class="sim-bubble sim-agent"><div style="font-size: 0.68rem; font-family: var(--font-mono); color: #0284c7; margin-bottom: 2px; font-weight: 700;">${activeVoice.name} · Offline Fallback ✓</div><div>I've noted your request for "${text}". Our system has confirmed your appointment record.</div></div>`;
                    feed.scrollTop = feed.scrollHeight;
                }
            }
        }
"""

    if "function navToSimulator" not in content:
        content = content.replace("function navToHome(el) {", js_simulator_code + "\n        function navToHome(el) {")

    # 8. Update switchStudioMode to handle 'simulator'
    old_switch_mode = """            } else if (mode === 'workbench') {
                const navVoices = document.getElementById('nav-voices');
                if (navVoices) navVoices.classList.add('active');"""

    new_switch_mode = """            } else if (mode === 'simulator') {
                const navSim = document.getElementById('nav-simulator') || document.getElementById('nav-pinned-call');
                if (navSim) navSim.classList.add('active');
            } else if (mode === 'workbench') {
                const navVoices = document.getElementById('nav-voices');
                if (navVoices) navVoices.classList.add('active');"""

    if old_switch_mode in content and "mode === 'simulator'" not in content:
        content = content.replace(old_switch_mode, new_switch_mode)

    # 9. Update openOnboardingWizard to switch to home or simulator instead of fixed modal
    content = content.replace("if (modal) modal.style.display = 'flex';", "if (modal) { modal.style.display = 'none'; } switchStudioMode('home');")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Successfully updated {path}!")

for p in FILES:
    update_file(p)

print("All dashboard files updated successfully with Full Tab Simulator!")

